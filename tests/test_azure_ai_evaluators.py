from insurer_ai.evaluation.azure_ai_evaluators import AzureAIEvaluationJudge
from insurer_ai.observability import configure_tracing
from tests.fakes import make_chunk


def test_judge_maps_sdk_scores_and_passes_context():
    seen = {}

    def groundedness(**kwargs):
        seen["groundedness"] = kwargs
        return {"groundedness": 4.0, "gpt_groundedness": 4.0, "groundedness_reason": "supported"}

    def relevance(**kwargs):
        return {"gpt_relevance": 5.0}  # older SDK key

    scores = AzureAIEvaluationJudge(groundedness, relevance).score("q", "a", [make_chunk()])

    assert (scores.groundedness, scores.relevance, scores.rationale) == (4, 5, "supported")
    assert "[auto-policy-faq-0]" in seen["groundedness"]["context"]


def test_judge_scores_unparseable_output_as_failure():
    scores = AzureAIEvaluationJudge(lambda **_: {}, lambda **_: {"relevance": "n/a"}).score(
        "q", "a", []
    )
    assert (scores.groundedness, scores.relevance) == (1, 1)


def test_tracing_is_off_without_connection_string():
    from insurer_ai.config.settings import Settings

    settings = Settings(azure_openai_endpoint="https://x", azure_search_endpoint="https://y")
    assert configure_tracing(settings) is False
