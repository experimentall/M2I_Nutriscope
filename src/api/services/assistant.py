from fastapi import HTTPException, status

from src.api.schemas.assistant import AssistantRequest, AssistantResponse
from src.assistant_langchain.assistant import Assistant


def generate_assistant_reply(
    payload: AssistantRequest,
    assistant: Assistant,
) -> AssistantResponse:
    try:
        reponse_ia = assistant.demander(question=payload.question)
    except Exception as exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le service d'assistant nutritionnel est temporairement indisponible.",
        ) from exception

    return AssistantResponse(reponse=reponse_ia)
