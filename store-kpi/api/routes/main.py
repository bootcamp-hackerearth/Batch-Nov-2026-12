from fastapi import FastAPI

from api.routes.admin import router as admin_router
from api.routes.regions import router as regions_router
from api.routes.stores import router as stores_router

app = FastAPI(title="Store KPI API")
app.include_router(stores_router)
app.include_router(regions_router)
app.include_router(admin_router)