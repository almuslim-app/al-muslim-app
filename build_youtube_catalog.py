#!/usr/bin/env python3
"""مولّد فهرس مقاطع قناة «مرئيات تطبيق المسلم» الكامل — بلا مفتاح API.

يجلب البيانات الوصفية العامة فقط (المعرّف والعنوان والمدة) لقائمة
رفع القناة العامة عبر yt-dlp بوضع --flat-playlist (لا تنزيل فيديو
ولا استخراج روابط بث)، ويكتب youtube-catalog.json بنفس مخطط فهرس
التطبيق (مصفوفة JSON) مرتّبًا الأحدث أولًا كما في قائمة الرفع.

يُشغَّل دوريًا من workflow مجدول في المستودع العام
almuslim-app/al-muslim-app (انظر update-youtube-catalog.yml بجانبه)
فيحدّث الفهرس تلقائيًا دون أي سر أو خطوة يدوية. التطبيق يدمج هذا
الفهرس مع أحدث 15 من تغذية RSS الرسمية فتظهر المقاطع الجديدة فورًا
حتى قبل تحديث الفهرس، والقديمة كلها من الفهرس.

الاستخدام: python3 build_youtube_catalog.py [مسار الإخراج]
"""
import json
import subprocess
import sys

CHANNEL_ID = "UCGxL11ptA2wzn2N7ReXlQ_Q"
UPLOADS_PLAYLIST = "UU" + CHANNEL_ID[2:]
PLAYLIST_URL = f"https://www.youtube.com/playlist?list={UPLOADS_PLAYLIST}"


def format_duration(seconds) -> str:
    if not isinstance(seconds, (int, float)) or seconds <= 0:
        return ""
    total = int(seconds)
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def fetch_entries() -> list:
    result = subprocess.run(
        [sys.executable, "-m", "yt_dlp", "--flat-playlist", "-J",
         "--no-warnings", PLAYLIST_URL],
        capture_output=True, text=True, timeout=600, check=True,
    )
    data = json.loads(result.stdout)
    return data.get("entries") or []


def build_catalog(entries: list) -> list:
    catalog = []
    seen = set()
    for entry in entries:
        video_id = (entry.get("id") or "").strip()
        title = (entry.get("title") or "").strip()
        if not video_id or not title or video_id in seen:
            continue
        if title in ("[Deleted video]", "[Private video]"):
            continue
        seen.add(video_id)
        catalog.append({
            "id": f"yt-{video_id}",
            "title": title,
            "subtitle": "مرئيات تطبيق المسلم",
            "category": "يوتيوب",
            "duration": format_duration(entry.get("duration")),
            "videoUrl": f"https://www.youtube.com/watch?v={video_id}",
            "thumbnailUrl": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
            "youtubeId": video_id,
            # قائمة الرفع المسطّحة لا تحمل تاريخ نشر؛ الترتيب
            # نفسه (الأحدث أولًا) هو مرجع الحداثة في التطبيق،
            # وتواريخ أحدث 15 تأتي من تغذية RSS عند الدمج.
            "publishedAt": "",
        })
    return catalog


def main() -> int:
    output = sys.argv[1] if len(sys.argv) > 1 else "youtube-catalog.json"
    catalog = build_catalog(fetch_entries())
    if len(catalog) < 16:
        # فهرس أقصر من حد RSS يعني جلبًا ناقصًا — لا نستبدل
        # فهرسًا كاملًا بناقص أبدًا.
        print(f"رفض: جُلب {len(catalog)} مقطعًا فقط، لن يُكتب الفهرس",
              file=sys.stderr)
        return 1
    with open(output, "w", encoding="utf-8") as fh:
        json.dump(catalog, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"كُتب {output}: {len(catalog)} مقطعًا")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
