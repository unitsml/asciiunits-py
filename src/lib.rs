//! PyO3 binding for the pinned AsciiUnits Rust runtime.
use asciiunits::{Error, Parser};
use pyo3::create_exception;
use pyo3::prelude::*;
use serde_json::Value;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::OnceLock;

create_exception!(asciiunits_py, AsciiUnitsNativeError, pyo3::exceptions::PyException);

static PARSER: OnceLock<Result<Parser, String>> = OnceLock::new();

fn parser() -> Result<&'static Parser, Error> {
    PARSER
        .get_or_init(|| Parser::new().map_err(|error| error.to_string()))
        .as_ref()
        .map_err(|message| Error::Artifact {
            message: message.clone(),
        })
}

fn panic_error() -> PyErr {
    AsciiUnitsNativeError::new_err(r#"{"category":"runtime","message":"native parser panicked"}"#)
}

fn error_payload(error: &Error) -> String {
    serde_json::to_string(error).unwrap_or_else(|_| {
        r#"{"category":"runtime","message":"could not serialize native error"}"#.to_string()
    })
}

fn encode(result: Result<Value, Error>) -> PyResult<String> {
    match result {
        Ok(value) => serde_json::to_string(&value).map_err(|error| {
            AsciiUnitsNativeError::new_err(
                serde_json::json!({
                    "category": "runtime",
                    "message": format!("could not serialize native reply: {error}"),
                })
                .to_string(),
            )
        }),
        Err(error) => Err(AsciiUnitsNativeError::new_err(error_payload(&error))),
    }
}

fn guarded<T>(operation: impl FnOnce() -> Result<T, Error>) -> PyResult<T> {
    match catch_unwind(AssertUnwindSafe(operation)) {
        Ok(Ok(value)) => Ok(value),
        Ok(Err(error)) => Err(AsciiUnitsNativeError::new_err(error_payload(&error))),
        Err(_) => Err(panic_error()),
    }
}

#[pyfunction]
fn abi_version() -> u32 {
    1
}

#[pyfunction]
fn parse_shape_json(text: &str) -> PyResult<String> {
    guarded(|| parser()?.parse_shape(text).map_err(Into::into)).and_then(|value| encode(Ok(value)))
}

#[pyfunction]
fn parse_json(text: &str) -> PyResult<String> {
    guarded(|| parser()?.parse(text).map_err(Into::into)).and_then(|value| encode(Ok(value)))
}

#[pyfunction]
fn parse_model_json(text: &str) -> PyResult<String> {
    enum Failure {
        Parse(Error),
        Model(asciiunits::typed::ModelError),
    }

    let outcome = catch_unwind(AssertUnwindSafe(|| -> Result<String, Failure> {
        let parser = parser().map_err(Failure::Parse)?;
        let model = parser.parse_model(text).map_err(Failure::Model)?;
        asciiunits::typed::to_portable_json(&model).map_err(Failure::Model)
    }));

    match outcome {
        Ok(Ok(json)) => Ok(json),
        Ok(Err(Failure::Parse(error))) => Err(AsciiUnitsNativeError::new_err(error_payload(&error))),
        Ok(Err(Failure::Model(asciiunits::typed::ModelError::Parse(error)))) => {
            Err(AsciiUnitsNativeError::new_err(error_payload(&error)))
        }
        Ok(Err(Failure::Model(error))) => Err(AsciiUnitsNativeError::new_err(
            serde_json::json!({
                "category": "model_error",
                "message": error.to_string(),
            })
            .to_string(),
        )),
        Err(_) => Err(panic_error()),
    }
}

#[pymodule]
fn asciiunits_py(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add(
        "AsciiUnitsNativeError",
        module.py().get_type::<AsciiUnitsNativeError>(),
    )?;
    module.add_function(wrap_pyfunction!(abi_version, module)?)?;
    module.add_function(wrap_pyfunction!(parse_shape_json, module)?)?;
    module.add_function(wrap_pyfunction!(parse_json, module)?)?;
    module.add_function(wrap_pyfunction!(parse_model_json, module)?)?;
    Ok(())
}
