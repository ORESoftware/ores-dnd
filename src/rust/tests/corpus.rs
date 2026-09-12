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
