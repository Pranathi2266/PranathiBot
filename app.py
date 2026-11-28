
import os
import shutil
import asyncio
import html

from uuid import uuid4
from urllib.parse import quote

from dotenv import load_dotenv
from fastapi import FastAPI, Request, UploadFile, File, Form
from fastapi.responses import (
    HTMLResponse,
    RedirectResponse,
    StreamingResponse,
)
from fastapi.templating import Jinja2Templates

from agent import run_agent, run_agent_stream
from database import (
    init_db,
    ensure_conversation,
    save_message,
    get_messages,
    list_conversations,
    rename_conversation,
    toggle_pin,
    archive_conversation,
    unarchive_conversation,
    delete_conversation,
    create_share_token,
    get_shared_conversation,
    remove_share_token,
)

from rag import add_document

load_dotenv()

app = FastAPI(title="PranathiBot")

templates = Jinja2Templates(directory="templates")

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# --------------------------------------------------
# STARTUP
# --------------------------------------------------

@app.on_event("startup")
def startup():
    init_db()
    print("PranathiBot started successfully!")


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def home(request: Request, thread_id: str = None):

    if not thread_id:
        thread_id = str(uuid4())

    history = get_messages(thread_id)
    conversations = list_conversations()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "request": request,
            "thread_id": thread_id,
            "history": history,
            "conversations": conversations
        }
    )


# --------------------------------------------------
# CHAT
# --------------------------------------------------

@app.post("/chat")
async def chat(
    request: Request,
    thread_id: str = Form(...),
    message: str = Form(...),
    file: UploadFile = File(None)
):
    try:
        message = message.strip()

        if not message:
            return RedirectResponse(
                url=f"/?thread_id={thread_id}",
                status_code=303
            )

        ensure_conversation(thread_id)

        # Upload and process document
        if file and file.filename:
            filename = os.path.basename(file.filename)
            extension = os.path.splitext(filename)[1].lower()

            if extension not in [".pdf", ".docx", ".txt", ".md"]:
                raise ValueError("Unsupported file format")

            unique_filename = f"{uuid4()}_{filename}"
            file_path = os.path.join(UPLOAD_DIR, unique_filename)

            content = await file.read()

            with open(file_path, "wb") as buffer:
                buffer.write(content)

            await asyncio.to_thread(
                add_document,
                file_path,
                thread_id
            )

            print("Document uploaded and indexed:", filename)

        # Save user message
        save_message(thread_id, "user", message)

        history = get_messages(thread_id)

        print("Starting PranathiBot streaming...")

        # Stream response from agent
        def generate_response():

            response_parts = []

            try:
                for chunk in run_agent_stream(
                    thread_id,
                    history[:-1],
                    message
                ):
                    response_parts.append(chunk)
                    yield chunk

                # Save complete response after streaming finishes
                final_response = "".join(response_parts)

                if final_response:
                    save_message(
                        thread_id,
                        "assistant",
                        final_response
                    )

                    print("Streaming response saved successfully")

            except Exception as e:
                print("STREAMING ERROR:", repr(e))
                yield "\n\nSorry, something went wrong while generating the response."

        return StreamingResponse(
            generate_response(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            }
        )

    except Exception as e:
        print("CHAT ERROR:", repr(e))

        return HTMLResponse(
            content=f"""
            <h2>PranathiBot Error</h2>
            <p>{html.escape(str(e))}</p>
            <a href="/?thread_id={quote(thread_id)}">Go back to chat</a>
            """,
            status_code=500
        )

    finally:
        if file:
            await file.close()


# --------------------------------------------------
# PIN / UNPIN
# --------------------------------------------------

@app.post("/conversation/{thread_id}/pin")
def pin_chat(thread_id: str):

    toggle_pin(thread_id)

    return RedirectResponse(
        url="/",
        status_code=303
    )


# --------------------------------------------------
# RENAME
# --------------------------------------------------

@app.post("/conversation/{thread_id}/rename")
def rename_chat(
    thread_id: str,
    new_title: str = Form(...)
):

    rename_conversation(thread_id, new_title)

    return RedirectResponse(
        url=f"/?thread_id={quote(thread_id)}",
        status_code=303
    )


# --------------------------------------------------
# ARCHIVE
# --------------------------------------------------

@app.post("/conversation/{thread_id}/archive")
def archive_chat(thread_id: str):

    archive_conversation(thread_id)

    return RedirectResponse(
        url="/",
        status_code=303
    )


# --------------------------------------------------
# ARCHIVED CHATS PAGE
# --------------------------------------------------

@app.get("/archive", response_class=HTMLResponse)
def archived_chats(request: Request):

    all_conversations = list_conversations(
        include_archived=True
    )

    archived = [
        item for item in all_conversations
        if item["is_archived"] == 1
    ]

    return templates.TemplateResponse(
        request=request,
        name="archive.html",
        context={
            "request": request,
            "conversations": archived
        }
    )


# --------------------------------------------------
# RESTORE ARCHIVED CHAT
# --------------------------------------------------

@app.post("/conversation/{thread_id}/restore")
def restore_chat(thread_id: str):

    unarchive_conversation(thread_id)

    return RedirectResponse(
        url="/archive",
        status_code=303
    )


# --------------------------------------------------
# DELETE
# --------------------------------------------------

@app.post("/conversation/{thread_id}/delete")
def delete_chat(thread_id: str):

    delete_conversation(thread_id)

    print("Conversation deleted:", thread_id)

    return RedirectResponse(
        url="/",
        status_code=303
    )


# --------------------------------------------------
# SHARE
# --------------------------------------------------

@app.post("/conversation/{thread_id}/share")
def share_chat(
    request: Request,
    thread_id: str
):

    token = create_share_token(thread_id)

    if not token:
        return HTMLResponse(
            "Conversation not found",
            status_code=404
        )

    share_url = str(request.base_url).rstrip("/") + f"/s/{token}"

    return HTMLResponse(
        content=f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Share PranathiBot Conversation</title>
            <style>
                body {{
                    font-family: Arial;
                    background: #f3f4f8;
                    padding: 50px;
                }}
                .container {{
                    max-width: 600px;
                    margin: auto;
                    background: white;
                    padding: 30px;
                    border-radius: 12px;
                }}
                input {{
                    width: 95%;
                    padding: 12px;
                    margin: 15px 0;
                }}
                button {{
                    padding: 12px 20px;
                    background: #5265d8;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    cursor: pointer;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h2>Conversation Share Link</h2>
                <p>Anyone with this link can view this conversation.</p>
                <input id="shareLink"
                       value="{html.escape(share_url, quote=True)}"
                       readonly>
                <button onclick="
                    navigator.clipboard.writeText(
                        document.getElementById('shareLink').value
                    ).then(() => alert('Link copied!'))
                ">Copy Link</button>
                <p><a href="/?thread_id={quote(thread_id)}">Back to chat</a></p>
            </div>
        </body>
        </html>
        """
    )


# --------------------------------------------------
# READ-ONLY SHARED CONVERSATION
# --------------------------------------------------

@app.get("/s/{token}", response_class=HTMLResponse)
def shared_chat(token: str):

    data = get_shared_conversation(token)

    if not data:
        return HTMLResponse(
            "<h2>Share link is invalid or expired.</h2>",
            status_code=404
        )

    title = html.escape(data["conversation"]["title"] or "Shared Chat")

    message_html = ""

    for message in data["messages"]:

        role = message["role"]

        if role not in ["user", "assistant"]:
            continue

        sender = "You" if role == "user" else "PranathiBot"

        content = html.escape(message["content"])

        message_html += f"""
            <div class="message {role}">
                <strong>{sender}</strong>
                <p>{content}</p>
            </div>
        """

    return HTMLResponse(
        content=f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{title} - PranathiBot</title>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    background: #f3f4f8;
                    margin: 0;
                    padding: 25px;
                }}
                h2 {{
                    text-align: center;
                }}
                .chat {{
                    max-width: 850px;
                    margin: 30px auto;
                }}
                .message {{
                    padding: 15px;
                    border-radius: 12px;
                    margin: 15px 0;
                    width: fit-content;
                    max-width: 75%;
                    white-space: pre-wrap;
                    overflow-wrap: anywhere;
                    line-height: 1.6;
                }}
                .user {{
                    background: #e1e8ff;
                    margin-left: auto;
                }}
                .assistant {{
                    background: white;
                    border: 1px solid #eee;
                    margin-right: auto;
                }}
            </style>
        </head>
        <body>
            <h2>{title}</h2>
            <div class="chat">
                {message_html}
            </div>
            <p style="text-align:center;">
                Shared from PranathiBot
            </p>
        </body>
        </html>
        """
    )


# --------------------------------------------------
# REMOVE SHARE LINK
# --------------------------------------------------

@app.post("/conversation/{thread_id}/unshare")
def unshare_chat(thread_id: str):

    remove_share_token(thread_id)

    return RedirectResponse(
        url=f"/?thread_id={quote(thread_id)}",
        status_code=303
    )


# --------------------------------------------------
# OLD UPLOAD ROUTE
# --------------------------------------------------

@app.post("/upload")
async def upload(
    thread_id: str = Form(...),
    file: UploadFile = File(...)
):
    try:
        ensure_conversation(thread_id)

        filename = os.path.basename(file.filename)
        unique_filename = f"{uuid4()}_{filename}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        await asyncio.to_thread(
            add_document,
            file_path,
            thread_id
        )

        print("Document uploaded successfully:", filename)

        return RedirectResponse(
            url=f"/?thread_id={thread_id}",
            status_code=303
        )

    except Exception as e:
        print("UPLOAD ERROR:", repr(e))

        return HTMLResponse(
            content=f"Upload error: {html.escape(str(e))}",
            status_code=500
        )

    finally:
        await file.close()


# --------------------------------------------------
# HISTORY
# --------------------------------------------------

@app.get("/history/{thread_id}", response_class=HTMLResponse)
def history(request: Request, thread_id: str):

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "request": request,
            "thread_id": thread_id,
            "history": get_messages(thread_id),
            "conversations": list_conversations(),
        },
    )


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():
    return {"status": "PranathiBot is running"}
