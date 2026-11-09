"""Case tracking for the web app: the child enters their code (and secret word, if they set one)."""
import hmac
import json

from django.core.cache import cache
from django.http import FileResponse, Http404, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from channels import voice_notes, voice_replies
from channels.voice_views import MAX_AUDIO, SPOKEN_LANGUAGES, UNHEARD, _json
from channels.gateway import _pin_hash
from core import ai_client, ai_triage, followup, sla, tracking
from core.models import Case, Message
from core.triage_rules import apply_rules

MAX_WRONG_WORDS = 8
LOCK_SECONDS = 15 * 60
MAX_REPLY_CHARS = 1000


def _body(request) -> dict:
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _owned_case(data):
    """The case for a code and secret word, or the error response to send back."""
    code = str(data.get("code") or "").strip().upper()[:12]
    word = str(data.get("word") or "").strip()[:60]
    case = Case.objects.filter(code__iexact=code).first() if code else None
    if case is None:
        return None, JsonResponse({"message": "We could not find that code. Please check it and try again."}, status=404)
    owner = case.reporter
    if owner and owner.pin_hash:
        key = f"track-wrong:{case.code}"
        if cache.get(key, 0) >= MAX_WRONG_WORDS:
            return None, JsonResponse({"needs_word": True, "message": "Too many tries. Please wait a few minutes."}, status=429)
        if not word:
            return None, JsonResponse({"needs_word": True, "message": "Please enter your secret word."}, status=403)
        if not hmac.compare_digest(_pin_hash(owner, word), owner.pin_hash):
            cache.set(key, cache.get(key, 0) + 1, LOCK_SECONDS)
            return None, JsonResponse({"needs_word": True, "message": "That secret word does not match."}, status=403)
    return case, None


def _add_child_message(case, text, why):
    """A new message from the child: the case reopens if it was closed, and urgent words raise it."""
    Message.objects.create(case=case, direction="in", text=text, channel="web")
    if case.status in followup.CLOSED or case.status in (Case.Status.RESOLVED, Case.Status.SAFETY_CHECK):
        followup.reopen(case, why)
    rules = apply_rules(text, case.pick)
    was = case.severity
    case.severity = max(case.severity, rules.severity)
    case.flags = sorted(set(case.flags) | set(rules.flags))
    case.save(update_fields=["severity", "flags"])
    if case.severity > was:
        sla.reset_clock(case, f"severity raised {was} -> {case.severity}")
        sla.once(case, "severity_raised", f"{was} -> {case.severity}: reply from child")
    ai_triage.schedule(case.id)


@csrf_exempt  # the anonymous app sets no cookies, so it has no CSRF token
@require_POST
def case_status(request):
    case, error = _owned_case(_body(request))
    if error:
        return error
    response = JsonResponse(tracking.track(case))
    response["Cache-Control"] = "no-store"
    return response


@csrf_exempt
@require_POST
def case_reply(request):
    """The child answers an officer from the tracking page; a closed case goes back to the queue."""
    data = _body(request)
    case, error = _owned_case(data)
    if error:
        return error
    text = str(data.get("text") or "").strip()[:MAX_REPLY_CHARS]
    if not text:
        return JsonResponse({"message": "Please write your message first."}, status=400)
    _add_child_message(case, text, "child replied to the officer")
    response = JsonResponse(tracking.track(case))
    response["Cache-Control"] = "no-store"
    return response


@csrf_exempt
@require_POST
def case_audio(request):
    """A voice reply, only for the child who owns the case (code and secret word, never in the address)."""
    data = _body(request)
    case, error = _owned_case(data)
    if error:
        return error
    name = str(data.get("file") or "")
    if not case.messages.filter(direction="out", text=voice_replies.marker(name)).exists():
        raise Http404
    try:
        path = voice_replies.path_for(name)
    except ValueError:
        raise Http404
    if not path.exists():
        raise Http404
    response = FileResponse(path.open("rb"), content_type=voice_replies.content_type(name))
    response["Cache-Control"] = "no-store"
    return response


@csrf_exempt
@require_POST
def case_voice(request):
    """A voice note from the tracking page. It joins the same case, so the officer hears it with the rest."""
    case, error = _owned_case({"code": request.POST.get("code"), "word": request.POST.get("word")})
    if error:
        return error
    audio = request.FILES.get("audio")
    if audio is None or audio.size == 0:
        return JsonResponse({"message": "No voice note was received."}, status=400)
    if audio.size > MAX_AUDIO:
        return JsonResponse({"message": "That voice note is too long. Please keep it short."}, status=413)
    data = audio.read()
    if not voice_notes.is_wav(data):
        return JsonResponse({"message": "That recording could not be read."}, status=400)
    spoken = request.POST.get("spoken")
    heard = ai_client.transcribe(data, "voice.wav", spoken if spoken in SPOKEN_LANGUAGES else None)
    text = ((heard or {}).get("text") or "").strip() or UNHEARD
    cues = voice_notes.clean_cues(_json(request.POST.get("cues")))
    voice_notes.attach(case, [voice_notes.save(data, cues)])
    _add_child_message(case, text[:MAX_REPLY_CHARS], "child sent a voice note")
    response = JsonResponse(tracking.track(case))
    response["Cache-Control"] = "no-store"
    return response
