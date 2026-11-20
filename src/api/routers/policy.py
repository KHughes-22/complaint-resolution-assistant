from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from src.api.errors import ApiError
from src.api.policy_deps import (
    get_answer_service,
    get_policy_access_labels,
)
from src.rag.answer.answer_service import (
    AnswerResponse,
    AnswerService,
    AnswerUnavailableError,
    InvalidAnswerError,
)
from src.rag.retrieval.retrieval_service import (
    RetrievalUnavailableError,
)


router = APIRouter(
    prefix="/policy",
    tags=["Policy"],
)


class PolicyQuery(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    question: str = Field(min_length=1)


@router.post(
    "/query",
    response_model=AnswerResponse,
)
def query_policy(
    request: PolicyQuery,
    authorized_access_labels: list[str] = Depends(
        get_policy_access_labels
    ),
    answer_service: AnswerService = Depends(
        get_answer_service
    ),
):
    try:
        return answer_service.answer(
            question=request.question,
            authorized_access_labels=(
                authorized_access_labels
            ),
        )

    except (
        RetrievalUnavailableError,
        AnswerUnavailableError,
    ) as exc:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "Policy answer service unavailable.",
        ) from exc

    except InvalidAnswerError as exc:
        raise ApiError(
            502,
            "INVALID_MODEL_RESPONSE",
            "The generated answer failed validation.",
        ) from exc

    except ValueError as exc:
        raise ApiError(
            422,
            "VALIDATION_ERROR",
            "The policy query could not be processed.",
        ) from exc