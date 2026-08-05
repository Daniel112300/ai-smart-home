from flask import Blueprint, current_app, request

from app.utils.responses import success_response


history_blueprint = Blueprint("history", __name__)


@history_blueprint.get("/history")
def list_history():
    entries = current_app.extensions["services"].repository.list_history()
    history_type = request.args.get("type")
    keyword = request.args.get("keyword", "").lower()
    selected_date = request.args.get("date")
    if history_type and history_type != "all":
        entries = [item for item in entries if item["history_type"] == history_type]
    if keyword:
        entries = [item for item in entries if keyword in item["message"].lower()]
    if selected_date:
        entries = [
            item for item in entries
            if str(item["created_at"]).startswith(selected_date)
        ]
    page = max(int(request.args.get("page", 1)), 1)
    page_size = min(max(int(request.args.get("page_size", 10)), 1), 100)
    start = (page - 1) * page_size
    return success_response({
        "items": entries[start:start + page_size],
        "page": page,
        "page_size": page_size,
        "total_items": len(entries),
    })
