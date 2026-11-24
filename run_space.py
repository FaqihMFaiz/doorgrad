import os
import spaces
import gradio as gr
import uvicorn

os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/app.db")
os.environ.setdefault("STORE_PREDICTIONS", "true")


@spaces.GPU(duration=1)
def _zerogpu_register():
    return "ok"


with gr.Blocks() as _dummy_demo:
    _btn = gr.Button("ping")
    _out = gr.Textbox()
    _btn.click(fn=_zerogpu_register, outputs=_out)


from app.main import app  # noqa: E402

if __name__ == "__main__":
    # Memicu startup hook ZeroGPU pada loopback port 7861 tanpa mengambil port 7860
    _dummy_demo.launch(
        prevent_thread_lock=True,
        server_name="127.0.0.1",
        server_port=7861,
        quiet=True,
        show_error=False,
        ssr_mode=False,
    )
    uvicorn.run(app, host="0.0.0.0", port=7860)