from scripts.run_error_matrix import error_scenarios, run_error_matrix


def test_error_matrix_runner_covers_expected_handled_failures() -> None:
    results = {result.slug: result for result in run_error_matrix()}

    assert set(results) == {scenario.slug for scenario in error_scenarios()}
    assert all(result.ok for result in results.values())
    assert results["unsupported-media-type"].http_status == 422
    assert results["unsupported-media-type"].error_title == "Check the selected file."
    assert results["empty-upload"].http_status == 422
    assert results["oversized-upload"].http_status == 413
    assert results["file-signature-mismatch"].http_status == 422
    assert results["extraction-not-configured"].http_status == 503
    assert results["extraction-not-configured"].error_title == "The review service is not ready."
    assert results["azure-services-unavailable"].http_status == 503
    assert results["azure-services-unavailable"].error_guidance is not None
    assert results["azure-timeout"].http_status == 503
    assert results["unexpected-runtime-error"].http_status == 503
    assert results["unexpected-runtime-error"].leaked_forbidden_text is False
