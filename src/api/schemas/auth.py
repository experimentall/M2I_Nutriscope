from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str = Field(
        ...,
        description="Jeton d'accès JWT signé à transmettre dans l'en-tête Authorization: Bearer <token>.",
        examples=[
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImV4cCI6MTc5NjEzNzIwMH0.signature"
        ],
    )
    token_type: str = Field(
        default="bearer",
        description="Type de jeton OAuth2 (toujours 'bearer').",
        examples=["bearer"],
    )
