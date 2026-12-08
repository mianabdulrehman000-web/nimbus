from django import template
register = template.Library()

@register.filter
def filesize(num):
    try:
        num = float(num)
    except (TypeError, ValueError):
        return "0 B"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(num) < 1024:
            return f"{num:.0f} {unit}" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} PB"

ICONS = {"image": "🖼️", "pdf": "📕", "video": "🎬", "audio": "🎵", "text": "📄",
         "archive": "🗜️", "word": "📘", "excel": "📗", "slides": "📙", "file": "📄"}

@register.filter
def kind_icon(kind):
    return ICONS.get(kind, "📄")
