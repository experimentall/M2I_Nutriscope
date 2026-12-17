from pydantic import BaseModel, ConfigDict, Field


class AssistantRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(
        ...,
        min_length=2,
        max_length=1000,
        description="Question posée à l'assistant nutritionnel NutriScope.",
        examples=[
            "Donne-moi le Nutri-Score et les valeurs nutritionnelles de 34315743 et explique ce qui pèse sur son score"
        ],
    )


class AssistantResponse(BaseModel):
    reponse: dict
