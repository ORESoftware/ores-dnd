//! Every instance under contracts/instances must be accepted (valid/) or
//! rejected (invalid/) by the Rust decoder, exactly as both schema authorities
//! decide it. This is the same verdict list the tjsv runtime evidence carries.
mod common;

use ores_dnd_core::corpus::{decode_declaration, DECLARATIONS};

#[test]
fn every_corpus_instance_gets_the_declared_verdict() {
    let corpus = common::corpus();
    assert!(
        corpus.len() >= 70,
        "corpus unexpectedly small: {}",
        corpus.len()
    );
    let mut failures = Vec::new();
    for (declaration, expectation, file, json) in &corpus {
        assert!(
            DECLARATIONS.contains(&declaration.as_str()),
            "unknown declaration dir {declaration}"
        );
        let verdict = match decode_declaration(declaration, json) {
            Ok(()) => "accepted",
            Err(_) => "rejected",
        };
        if verdict != *expectation {
            failures.push(format!(
                "{declaration}/{expectation}/{file}: rust said {verdict}"
            ));
        }
    }
    assert!(
        failures.is_empty(),
        "corpus divergences:\n{}",
        failures.join("\n")
    );
}

#[test]
fn every_declaration_has_corpus_coverage() {
    let corpus = common::corpus();
    for declaration in DECLARATIONS {
        assert!(
            corpus
                .iter()
                .any(|(d, e, _, _)| d == declaration && *e == "accepted"),
            "{declaration} has no valid instance"
        );
        assert!(
            corpus
                .iter()
                .any(|(d, e, _, _)| d == declaration && *e == "rejected"),
            "{declaration} has no invalid instance"
        );
    }
}

/// The declaration decoder refuses an over-sized document before parsing it,
/// for every declaration, with the same message — the bound every language's
/// `decodeDeclaration` mirrors.
#[test]
fn oversized_documents_are_refused_before_parsing() {
    let bound = ores_dnd_core::wire::DECLARATION_JSON_MAX_BYTES;
    let huge = format!("\"{}\"", "a".repeat(bound));
    for declaration in DECLARATIONS {
        let err = decode_declaration(declaration, &huge)
            .expect_err(declaration)
            .to_string();
        assert!(
            err.starts_with("declaration JSON too large:"),
            "{declaration}: {err}"
        );
    }
    // exactly at the bound the document is parsed (and judged on content)
    let at_bound = format!("{}{}", " ".repeat(bound - 2), "{}");
    assert_eq!(at_bound.len(), bound);
    let err = decode_declaration("DndEnvelope", &at_bound)
        .unwrap_err()
        .to_string();
    assert!(!err.starts_with("declaration JSON too large:"), "{err}");
}

/// No declared property is nullable. `serde` would map an explicit `null` onto
/// `Option::None` (absence); the wire layer refuses it instead, so a runtime
/// never accepts a document both schema authorities reject.
#[test]
fn explicit_null_is_not_absence() {
    let envelope = r#"{"protocol":"ores.dnd/v1","dragId":"d","sourceRuntime":"r","allowedOperations":["copy"],"items":[{"kind":"text","mediaType":"text/plain","data":""}]}"#;
    let policy = r#"{"targetId":"z","allowedOperations":["copy"],"acceptedKinds":["text"]}"#;
    let cases: &[(&str, &str, &str)] = &[
        (
            "DndItem",
            r#"{"kind":"text","mediaType":"text/plain","data":"","name":null}"#,
            "name",
        ),
        (
            "DndEnvelope",
            &envelope.replace(r#""items""#, r#""formId":null,"items""#),
            "formId",
        ),
        (
            "DndEnvelope",
            &envelope.replace(r#""items""#, r#""traceparent":null,"items""#),
            "traceparent",
        ),
        (
            "DndDropPolicy",
            &policy.replace("}", r#","maxItems":null}"#),
            "maxItems",
        ),
        (
            "DndDropPolicy",
            &policy.replace("}", r#","acceptedMediaTypes":null}"#),
            "acceptedMediaTypes",
        ),
        (
            "DndDropPolicy",
            &policy.replace("}", r#","formId":null}"#),
            "formId",
        ),
        (
            "DndDropResult",
            r#"{"dragId":"d","accepted":false,"errorCode":null}"#,
            "errorCode",
        ),
        (
            "DndDropResult",
            r#"{"dragId":"d","accepted":true,"operation":null}"#,
            "operation",
        ),
        (
            "DndTelemetryEvent",
            r#"{"phase":"drop","dragId":"d","sourceRuntime":"r","itemCount":1,"targetId":null}"#,
            "targetId",
        ),
        (
            "DndSessionInput",
            r#"{"kind":"cancel","envelope":null}"#,
            "envelope",
        ),
        (
            "DndSessionInput",
            r#"{"kind":"cancel","policy":null}"#,
            "policy",
        ),
        (
            "DndSessionInput",
            r#"{"kind":"cancel","preferredOperation":null}"#,
            "preferredOperation",
        ),
        (
            "DndSessionSnapshot",
            r#"{"state":"idle","errorCode":null}"#,
            "errorCode",
        ),
        (
            "DndSessionTrace",
            r#"{"id":"t","description":null,"inputs":[{"kind":"cancel"}],"expected":[{"state":"idle"}]}"#,
            "description",
        ),
    ];
    for (declaration, json, field) in cases {
        assert!(
            decode_declaration(declaration, json).is_err(),
            "{declaration}.{field}: explicit null must be refused"
        );
        let absent = decode_declaration(
            declaration,
            &json
                .replace(&format!(r#","{field}":null"#), "")
                .replace(&format!(r#""{field}":null,"#), ""),
        );
        assert!(absent.is_ok(), "{declaration} without {field}: {absent:?}");
    }
}
