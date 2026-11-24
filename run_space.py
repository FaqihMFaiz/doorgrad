import os
import spaces
import uvicorn

os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/app.db")
os.environ.setdefault("STORE_PREDICTIONS", "true")


@spaces.GPU
def _zerogpu_register():
    return True


from app.main import app  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)