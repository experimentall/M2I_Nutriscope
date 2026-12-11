from fastapi import Depends, Request
import pandas as pd
from src.assistant_langchain.outils import CatalogueOutils
from src.assistant_langchain.assistant import Assistant

def get_outils(request: Request) -> CatalogueOutils:
    return request.app.state.outils


def get_df(request: Request) -> pd.DataFrame:
    return request.app.state.df


def get_assistant(outils: CatalogueOutils = Depends(get_outils)) -> Assistant:
    return Assistant(catalogue_outils=outils)
