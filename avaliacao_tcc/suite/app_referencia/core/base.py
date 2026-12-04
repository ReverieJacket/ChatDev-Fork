"""Infraestrutura do app de referência: erros, autenticação, validação e regras de cálculo."""
import datetime
import json
import re

from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.http import HttpResponse, JsonResponse

from .models import Goal, History, Membership, Milestone, Task, Token


class Err(Exception):
    def __init__(self, status, code, msg, fields=None, details=None):
        self.status, self.code, self.msg, self.fields, self.details = status, code, msg, fields, details


def bad(msg, field="non_field", details=None):
    return Err(400, "validation_error", msg, {field: [msg]}, details)


def denied(msg="You do not have permission to perform this action."):
    return Err(403, "permission_denied", msg)


def notfound():
    return Err(404, "not_found", "Not found.")


def conflict(msg, details=None):
    return Err(409, "conflict", msg, details=details)


def err_response(e):
    body = {"code": e.code, "message": e.msg}
    if e.fields and e.code == "validation_error":
        body["fields"] = e.fields
    if e.details:
        body["details"] = e.details
    return JsonResponse({"error": body}, status=e.status)


def authenticate(request):
    parts = request.headers.get("Authorization", "").split(" ")
    if len(parts) == 2 and parts[0] == "Bearer" and parts[1]:
        t = Token.objects.filter(key=parts[1]).select_related("user").first()
        if t and t.user.status == "active":
            return t.user
    raise Err(401, "not_authenticated", "Authentication credentials are missing or invalid.")


def route(auth=True, **handlers):
    def view(request, **kw):
        try:
            user = authenticate(request) if auth else None
            h = handlers.get(request.method)
            if not h:
                raise Err(405, "method_not_allowed", "Method not allowed.")
            data = {}
            if request.body:
                try:
                    data = json.loads(request.body)
                except ValueError:
                    raise bad("Malformed JSON.")
                if not isinstance(data, dict):
                    raise bad("The body must be a JSON object.")
            with transaction.atomic():
                out = h(user, data, request.GET, **kw)
        except Err as e:
            return err_response(e)
        except ObjectDoesNotExist:
            return err_response(notfound())
        if out is None:
            return HttpResponse(status=204)
        status = 200
        if isinstance(out, tuple):
            out, status = out
        return JsonResponse(out, status=status, safe=False)
    return view


# ---------------------------------------------------------------- validação
def text(d, k, required=True):
    v = d.get(k)
    if v is None or v == "":
        if required:
            raise bad(f"{k} is required.", k)
        return ""
    if not isinstance(v, str):
        raise bad(f"{k} must be a string.", k)
    return v


def date(d, k, required=True):
    v = d.get(k)
    if v is None:
        if required:
            raise bad(f"{k} is required.", k)
        return None
    try:
        return datetime.date.fromisoformat(v)
    except (TypeError, ValueError):
        raise bad(f"{k} must be a date (YYYY-MM-DD).", k)


def choice(d, k, options, default=None):
    v = d.get(k, default)
    if isinstance(v, (dict, list)) or v not in options:
        raise bad(f"{k} must be one of: {', '.join(options)}.", k)
    return v


def ref(model, d, k, **filt):
    v = d.get(k)
    if v is None:
        return None
    if isinstance(v, (dict, list, bool)):
        raise bad(f"{k} is invalid.", k)
    try:
        obj = model.objects.filter(pk=v, **filt).first()
    except (TypeError, ValueError):
        obj = None
    if not obj:
        raise bad(f"{k} does not exist.", k)
    return obj


def check_password(p, k="password"):
    ok = isinstance(p, str) and len(p) >= 8 and re.search(r"[A-Z]", p) and re.search(r"[a-z]", p) \
        and re.search(r"\d", p) and re.search(r"[^A-Za-z0-9]", p)
    if not ok:
        raise bad("The password must have at least 8 characters, with an uppercase letter, a lowercase "
                  "letter, a digit and a special character.", k)


def check_dates(start, end, project=None):
    if start > end:
        raise bad("The start date cannot be after the end date.", "start_date")
    if project and (start < project.start or end > project.end):
        raise bad("The dates must be within the project's dates.", "start_date")


# ---------------------------------------------------------------- papéis
def today():
    return datetime.date.today()


def role_in(u, p):
    if u is None or u.status != "active":
        return None
    if u.role == "admin":
        return "manager"
    ms = Membership.objects.filter(project=p, user=u).first()
    return ms.role if ms else None


def can_receive(u, p):
    return role_in(u, p) in ("manager", "collaborator")


def log(task, author, field, old, new):
    History.objects.create(task=task, author=author, at=datetime.datetime.now(datetime.timezone.utc),
                           field=field, old=old, new=new)


def reassess(u, author):
    """Tira do usuário as tarefas e a posse de metas/marcos que ele não pode mais ter."""
    for t in Task.objects.filter(assignee=u).select_related("project"):
        if not can_receive(u, t.project):
            t.assignee = None
            t.save()
            log(t, author, "assignee", u.name, None)
    for model in (Goal, Milestone):
        for it in model.objects.filter(owner=u).select_related("project"):
            if role_in(u, it.project) != "manager":
                it.owner = None
                it.save()


# ---------------------------------------------------------------- cálculos
def stats(qs):
    counted = qs.exclude(status__category="cancelled")
    return counted.filter(status__category="completed").count(), counted.count()


def pct(c, n):
    return int(100 * c / n + 0.5) if n else 0


def elapsed(start, end):
    h = today()
    if h < start:
        return 0.0
    if end == start:
        return 1.0
    return min(1.0, (h - start).days / (end - start).days)


def milestone_done(ms):
    c, n = stats(Task.objects.filter(milestone=ms))
    return n > 0 and c == n


def milestone_state(ms):
    tasks = Task.objects.filter(milestone=ms)
    c, n = stats(tasks)
    prog = c / n if n else 0
    h = today()
    if n > 0 and c == n:
        return "completed"
    if h > ms.end:
        return "overdue"
    if (elapsed(ms.start, ms.end) >= 0.75 and prog < 0.75) or \
            (ms.start <= h and ms.depends_on and not milestone_done(ms.depends_on)):
        return "at_risk"
    if ms.start <= h or tasks.filter(status__category="started").exists():
        return "in_progress"
    return "upcoming"


def goal_status(g):
    c, n = stats(Task.objects.filter(milestone__goal=g))
    prog = c / n if n else 0
    if g.marked:
        return "not_achieved"
    if n > 0 and c == n:
        return "achieved"
    if today() > g.end:
        return "not_achieved"
    if elapsed(g.start, g.end) >= 0.75 and prog < 0.75:
        return "at_risk"
    return "on_track"


def sprint_numbers(s):
    qs = Task.objects.filter(sprint=s)
    c, n = stats(qs)
    cats = {k: qs.filter(status__category=k).count() for k in ("unstarted", "started", "completed", "cancelled")}
    return {"total": qs.count(), "by_category": cats, "completed": c, "counted": n,
            "progress": pct(c, n), "exact": c / n if n else 0}


def sprint_info(s):
    nums = s.snapshot or sprint_numbers(s)
    h = today()
    if h < s.start:
        st = "planned"
    elif h > s.end:
        st = "completed"
    elif elapsed(s.start, s.end) >= 0.75 and nums["exact"] < 0.75:
        st = "at_risk"
    else:
        st = "current"
    return st, nums


def burndown(s):
    tasks = list(Task.objects.filter(sprint=s).exclude(status__category="cancelled").select_related("status"))
    out, day = [], s.start
    while day <= today():
        pending = 0
        for t in tasks:
            done = t.status.category == "completed" and t.completed_on and t.completed_on <= day
            pending += 0 if done else 1
        out.append({"date": day.isoformat(), "pending": pending})
        day += datetime.timedelta(days=1)
    return out
