from elasticapm.contrib.starlette import ElasticAPM
from starlette.middleware.cors import CORSMiddleware
from .apm import apm
from .setting import env

origins = env.ALLOWED_ORIGINS.split(",")

def setup_middleware(app):
    app.add_middleware(
        CORSMiddleware, 
        allow_origins=origins, 
        allow_credentials=True, 
        allow_headers=["*"],
        allow_methods=["GET", "POST", "OPTIONS"],
        max_age=600,
    )
    if env.ENABLE_APM == 1:
        app.add_middleware(ElasticAPM, client=apm.client)
