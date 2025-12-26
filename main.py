import uvicorn
from app import bis_app
from notification import notification_router
from scheduler import scheduler_router

def main():
    bis_app.include_router(notification_router)
    bis_app.include_router(scheduler_router)
    uvicorn.run(bis_app, host="127.0.0.1", port=5000)

if __name__ == "__main__":
    main()