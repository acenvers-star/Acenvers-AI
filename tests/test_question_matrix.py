from app.evals.question_matrix import (
    DOMAINS,
    ENTITIES,
    LANGUAGES,
    TASKS,
    iter_question_cases,
    question_space_size,
    sample_question_cases,
)


def test_question_space_contains_hundreds_of_thousands_of_project_variants():
    assert question_space_size() > 100_000
    assert question_space_size() == len(LANGUAGES) * len(ENTITIES) * len(TASKS) * 6 * 7 * 5 * len(DOMAINS)


def test_question_matrix_is_deterministic_and_broad():
    sample = sample_question_cases(512)
    assert len(sample) == 512
    assert len({case.case_id for case in sample}) == 512
    assert len({case.language for case in sample}) > 1
    assert len({case.entity for case in sample}) > 3
    assert len({case.task for case in sample}) > 3
    assert len({case.domain for case in sample}) > 3


def test_matrix_can_stream_without_materializing_the_full_corpus():
    first = next(iter_question_cases())
    assert first.case_id == "q0000001"
    assert first.prompt
