from fastapi import FastAPI, HTTPException, status, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
import re

app = FastAPI()

assets = [
    {"id": 1,"serial_number": "SN-MAC-01","model": "MacBook Pro M3","stock_available": 5,"status": "READY"},
    {"id": 2,"serial_number": "SN-DELL-02","model": "Dell UltraSharp 27","stock_available": 10,"status": "READY"},
    {"id": 3,"serial_number": "SN-THINK-03","model": "ThinkPad X1 Carbon","stock_available": 0,"status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]


class AssetModel(BaseModel):
    serial_number: str
    model: str = Field(min_length=2, max_length=255)
    stock_available: int
    status: str


class AllocationModel(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int
    start_date: str
    duration_months: int


class BaseResponse(BaseModel):
    status_code: int
    message: str
    data: Optional[Any] = None
    errors: Optional[Any] = None
    timestamp: str
    path: str


def response_model(status_code: int, message: str, data: Any = None, errors: Any = None, path: str = None):
    return BaseResponse(
        status_code=status_code,
        message=message,
        data=data,
        errors=errors,
        timestamp=datetime.now().isoformat(),
        path=path
    )


def failed_model(status_code: int, message: str, data: Any = None, errors: Any = None, path: str = None):
    return JSONResponse(
        status_code=status_code,
        content={
            "status_code": status_code,
            "message": message,
            "data": data,
            "errors": errors,
            "timestamp": datetime.now().isoformat(),
            "path": path
        }
    )


@app.exception_handler(HTTPException)
def http_exception_handler(request: Request, exc: HTTPException):
    return failed_model(
        status_code=exc.status_code,
        message=exc.detail,
        errors="Thất bại",
        path=request.url.path
    )


@app.exception_handler(RequestValidationError)
def validation_handler(request: Request, exc: RequestValidationError):
    return failed_model(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Dữ liệu không hợp lệ",
        errors=exc.errors(),
        path=request.url.path
    )


@app.exception_handler(Exception)
def runtime_handler(request: Request, exc: Exception):
    return failed_model(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Lỗi hệ thống",
        errors=str(exc),
        path=request.url.path
    )


@app.post("/assets", status_code=status.HTTP_201_CREATED)
def create_asset(asset: AssetModel, request: Request):

    for item in assets:
        if item["serial_number"] == asset.serial_number:
            raise HTTPException(
                status_code=400,
                detail="Serial number đã tồn tại"
            )

    if asset.stock_available < 0:
        raise HTTPException(
            status_code=400,
            detail="Số lượng tồn kho phải lớn hơn hoặc bằng 0"
        )

    if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(
            status_code=400,
            detail="Trạng thái không hợp lệ"
        )

    new_asset = {
        "id": len(assets) + 1,
        "serial_number": asset.serial_number,
        "model": asset.model,
        "stock_available": asset.stock_available,
        "status": asset.status
    }

    assets.append(new_asset)

    return response_model(
        status_code=201,
        message="Thêm tài sản thành công",
        data=new_asset,
        path=request.url.path
    )


@app.get("/assets")
def get_assets(
    request: Request,
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    min_stock: Optional[int] = None
):

    result = assets

    if keyword:
        pattern = re.compile(keyword, re.IGNORECASE)
        result = [
            item for item in result
            if pattern.search(item["serial_number"])
            or pattern.search(item["model"])
        ]

    if status:
        result = [
            item for item in result
            if item["status"] == status
        ]

    if min_stock is not None:
        result = [
            item for item in result
            if item["stock_available"] >= min_stock
        ]

    return response_model(
        status_code=200,
        message="Thành công",
        data=result,
        path=request.url.path
    )


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int, request: Request):

    for item in assets:
        if item["id"] == asset_id:
            return response_model(
                status_code=200,
                message="Thành công",
                data=item,
                path=request.url.path
            )

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset: AssetModel, request: Request):

    for item in assets:

        if item["id"] == asset_id:

            for check in assets:
                if check["id"] != asset_id and check["serial_number"] == asset.serial_number:
                    raise HTTPException(
                        status_code=400,
                        detail="Serial number đã tồn tại"
                    )

            if asset.stock_available < 0:
                raise HTTPException(
                    status_code=400,
                    detail="Số lượng tồn kho phải lớn hơn hoặc bằng 0"
                )

            if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
                raise HTTPException(
                    status_code=400,
                    detail="Trạng thái không hợp lệ"
                )

            item["serial_number"] = asset.serial_number
            item["model"] = asset.model
            item["stock_available"] = asset.stock_available
            item["status"] = asset.status

            return response_model(
                status_code=200,
                message="Cập nhật thành công",
                data=item,
                path=request.url.path
            )

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int, request: Request):

    for item in assets:
        if item["id"] == asset_id:

            assets.remove(item)

            return response_model(
                status_code=200,
                message="Xóa thành công",
                data=item,
                path=request.url.path
            )

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )
@app.post("/allocations", status_code=status.HTTP_201_CREATED)
def create_allocation(allocation: AllocationModel, request: Request):

    asset = None

    for item in assets:
        if item["id"] == allocation.asset_id:
            asset = item
            break

    if asset is None:
        raise HTTPException(
            status_code=404,
            detail="Asset not found"
        )

    if asset["status"] != "READY":
        raise HTTPException(
            status_code=400,
            detail="Thiết bị không ở trạng thái READY"
        )

    if allocation.allocated_quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Số lượng cấp phát phải lớn hơn 0"
        )

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(
            status_code=400,
            detail="Số lượng cấp phát vượt quá tồn kho"
        )

    email_pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

    if not re.match(email_pattern, allocation.employee_email):
        raise HTTPException(
            status_code=400,
            detail="Email không hợp lệ"
        )

    if allocation.duration_months < 1 or allocation.duration_months > 12:
        raise HTTPException(
            status_code=400,
            detail="Thời gian cấp phát phải từ 1 đến 12 tháng"
        )

    asset["stock_available"] -= allocation.allocated_quantity

    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"

    new_allocation = {
        "id": len(allocations) + 1,
        "asset_id": allocation.asset_id,
        "employee_email": allocation.employee_email,
        "allocated_quantity": allocation.allocated_quantity,
        "start_date": allocation.start_date,
        "duration_months": allocation.duration_months
    }

    allocations.append(new_allocation)

    return response_model(
        status_code=201,
        message="Đăng ký cấp phát thành công",
        data=new_allocation,
        path=request.url.path
    )


@app.get("/allocations")
def get_allocations(request: Request):

    return response_model(
        status_code=200,
        message="Thành công",
        data=allocations,
        path=request.url.path
    )