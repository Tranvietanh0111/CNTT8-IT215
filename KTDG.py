from fastapi import FastAPI, HTTPException, Request, status
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field

app = FastAPI()
tickets_db = [
    {"id": 1, "movie_name": "Doctor Strange 3","room_code": "IMAX-01", "quantity": 2, "status": "confirmed"},
    {"id": 2, "movie_name": "Avatar 3", "room_code": "PREMIUM-02","quantity": 1, "status": "confirmed"}
]


class TicketCreate(BaseModel):
    movie_name: str = Field(..., min_length=1,description="Tên phim không được để trống")
    room_code: str = Field(..., min_length=1,description="Mã phòng không được để trống")
    quantity: int = Field(..., ge=1, le=10,description="Số lượng vé phải từ 1 đến 10")


def create_response(status_code: int, message: str, data, error, path: str):
    return JSONResponse(
        status_code=status_code,
        content={
            "statusCode": status_code,
            "message": message,
            "data": data,
            "error": error,
            "path": path
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict):
        message = exc.detail.get("message", "Lỗi xử lý yêu cầu")
        error = exc.detail.get("error", "Lỗi không xác định")
    else:
        message = "Lỗi hệ thống"
        error = str(exc.detail)
    return create_response(exc.status_code, message, None, error, request.url.path)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return create_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Lỗi định dạng dữ liệu đầu vào!",
        data=None,
        path=request.url.path
    )


@app.get("/tickets")
def get_tickets():
    return create_response(200, "Lấy danh sách vé thành công!", tickets_db, None)


@app.post("/tickets", status_code=status.HTTP_201_CREATED)
def create_ticket(ticket: TicketCreate, request: Request):
    for t in tickets_db:
        if t["movie_name"] == ticket.movie_name and t["room_code"] == ticket.room_code:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Lỗi: Vé xem phim tại phòng chiếu này đã được đặt!",
                    "error": "ERR-CINE-01: Ticket conflict for movie and room combination."
                }
            )
    new_id = max((t["id"] for t in tickets_db), default=0) + 1
    new_ticket = {
        "id": new_id,
        "movie_name": ticket.movie_name,
        "room_code": ticket.room_code,
        "quantity": ticket.quantity,
        "status": "confirmed"
    }
    tickets_db.append(new_ticket)

    return create_response(201, "Đặt vé thành công!", new_ticket, None, request.url.path)


@app.delete("/tickets/{ticket_id}")
def delete_ticket(ticket_id: int, request: Request):
    for index, t in enumerate(tickets_db):
        if t["id"] == ticket_id:
            tickets_db.pop(index)
            return create_response(200, "Hủy vé thành công!", None, None, request.url.path)

    raise HTTPException(
        status_code=404,
        detail={
            "message": "Lỗi: Không tìm thấy mã vé yêu cầu!",
            "error": "ERR-CINE-02: Ticket ID does not exist."
        }
    )

