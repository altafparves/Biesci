from app.schemas.domain import CamelModel


class ExportJobResponse(CamelModel):
    job_id: str
    status: str
    download_url: str

