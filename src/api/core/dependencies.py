from typing import Annotated

import pandas as pd
from fastapi import Depends, Request

from src.assistant_langchain.assistant import Assistant
from src.assistant_langchain.outils import CatalogueOutils


def get_outils(request: Request) -> CatalogueOutils:
    return request.app.state.outils


def get_df(request: Request) -> pd.DataFrame:
    return request.app.state.df


def get_assistant(outils: Annotated[CatalogueOutils, Depends(get_outils)]) -> Assistant:
    return Assistant(catalogue_outils=outils)
