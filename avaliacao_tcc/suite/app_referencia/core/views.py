"""Operações do app de referência (uma função por método de cada rota)."""
import secrets

from django.conf import settings
from django.contrib.auth.hashers import check_password as hash_ok
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail

from .base import (Err, bad, burndown, can_receive, check_dates, check_password, choice, conflict, date, denied,
                   goal_status, log, milestone_state, notfound, pct, reassess, ref, role_in, sprint_info,
                   sprint_numbers, stats, text, today)
from .models import (Comment, Dependency, Goal, History, Invitation, Membership, Milestone, Org, Project, Sprint,
                     Status, Task, Token, User)

PRIORITIES = ["low", "medium", "high", "urgent"]
EFFORTS = ["S", "M", "L", "XL"]
ROLES = ["manager", "collaborator", "guest"]
CATEGORIES = ["unstarted", "started", "completed", "cancelled"]
INITIAL = [("Open", "unstarted"), ("In progress", "started"), ("Blocked", "started"),
           ("Awaiting review", "started"), ("Completed", "completed"), ("Cancelled", "cancelled")]


# ------------------------------------------------------------ utilidades
def new_token(u):
    return Token.objects.create(user=u, key=secrets.token_hex(20)).key


def uref(u):
    return None if u is None else {"id": u.id, "name": u.name, "email": u.email}


def admin_only(u):
    if u.role != "admin":
        raise denied("Only an Administrator can perform this action.")


def project_for(u, pid, *roles):
    p = Project.objects.filter(pk=pid).first()
    r = role_in(u, p) if p else None
    if r is None:
        raise notfound()
    if roles and r not in roles:
        raise denied()
    return p, r


def item_for(model, u, pk, *roles):
    it = model.objects.filter(pk=pk).select_related("project").first()
    if not it:
        raise notfound()
    _, r = project_for(u, it.project_id, *roles)
    return it, r


def n_comments(kind, pk):
    return Comment.objects.filter(kind=kind, item_id=pk).count()


def confirm_children(q, d, children):
    if children and str(q.get("confirm", d.get("confirm", ""))).lower() not in ("true", "1"):
        raise bad("This item has child items; confirm the deletion to delete them too.", "confirm",
                  {"children": children})


def brief(t):
    return {"id": t.id, "number": t.number, "title": t.title}


# ------------------------------------------------------------ acesso e organização
def setup(u, d, q):
    if Org.objects.exists():
        raise conflict("The initial setup has already been done.")
    org, name, email = text(d, "organization"), text(d, "name"), text(d, "email")
    check_password(d.get("password"))
    Org.objects.create(name=org)
    user = User.objects.create(name=name, email=email, password=make_password(d["password"]),
                               role="admin", status="active")
    return {"token": new_token(user), "user": uref(user)}, 201


def login(u, d, q):
    user = User.objects.filter(email=d.get("email") if isinstance(d.get("email"), str) else None).first()
    pw = d.get("password")
    if not user or user.status != "active" or not isinstance(pw, str) or not hash_ok(pw, user.password):
        raise Err(401, "not_authenticated", "Invalid credentials.")
    return {"token": new_token(user)}


def link_of(inv):
    return f"{settings.PUBLIC_URL.rstrip('/')}/activate/{inv.token}"


def invite(u, d, q):
    admin_only(u)
    email = text(d, "email")
    role = choice(d, "role", ["admin", "member"])
    projects = []
    items = d.get("projects") or []
    if not isinstance(items, list):
        raise bad("projects must be a list.", "projects")
    for it in items:
        if not isinstance(it, dict):
            raise bad("projects is invalid.", "projects")
        p = ref(Project, it, "project")
        if not p:
            raise bad("project is required.", "projects")
        projects.append({"project": p.id, "role": choice(it, "role", ROLES)})
    user = User.objects.filter(email=email).first()
    was_deleted = False
    if user and user.status != "deleted":
        raise bad("This email already belongs to a user or to a pending invitation.", "email")
    if user:
        was_deleted, user.status = True, "pending"
        user.save()
    else:
        user = User.objects.create(email=email, role=role, status="pending")
    inv = Invitation.objects.create(user=user, inviter=u, token=secrets.token_hex(20), role=role,
                                    projects=projects, was_deleted=was_deleted)
    org = Org.objects.first().name
    send_mail(f"Invitation to {org}",
              f"{u.name} invited you to join {org}.\nActivate your account: {link_of(inv)}\n",
              None, [email])
    return {"id": inv.id, "user_id": user.id, "email": email, "status": "pending",
            "activation_link": link_of(inv)}, 201


def invitation_delete(u, d, q, pk):
    admin_only(u)
    inv = Invitation.objects.get(pk=pk)
    if inv.used:
        raise conflict("This invitation has already been activated.")
    user = inv.user
    inv.delete()
    if inv.was_deleted:
        user.status = "deleted"
        user.save()
    else:
        user.delete()


def invitation_link(u, d, q, pk):
    admin_only(u)
    inv = Invitation.objects.get(pk=pk)
    if inv.used:
        raise conflict("This invitation has already been activated.")
    return {"activation_link": link_of(inv)}


def activate(u, d, q, token):
    inv = Invitation.objects.filter(token=token).select_related("user").first()
    if not inv:
        raise notfound()
    if inv.used:
        raise conflict("This activation link has already been used.")
    name = text(d, "name")
    check_password(d.get("password"))
    user = inv.user
    user.name, user.password, user.role, user.status = name, make_password(d["password"]), inv.role, "active"
    user.save()
    Membership.objects.filter(user=user).delete()
    for it in inv.projects:
        if Project.objects.filter(pk=it["project"]).exists():
            Membership.objects.create(user=user, project_id=it["project"], role=it["role"])
    inv.used = True
    inv.save()
    return {"token": new_token(user), "user": uref(user)}


def users_list(u, d, q):
    admin_only(u)
    return [{"id": x.id, "name": x.name, "email": x.email, "role": x.role, "status": x.status}
            for x in User.objects.exclude(status="deleted").order_by("id")]


def last_admin(target):
    return target.role == "admin" and target.status == "active" and \
        User.objects.filter(role="admin", status="active").count() == 1


def user_patch(u, d, q, pk):
    admin_only(u)
    target = User.objects.exclude(status="deleted").get(pk=pk)
    role = choice(d, "role", ["admin", "member"])
    if role == "member" and last_admin(target):
        raise conflict("The organization must keep at least one Administrator.")
    target.role = role
    target.save()
    reassess(target, u)
    return {"id": target.id, "role": target.role}


def user_delete(u, d, q, pk):
    admin_only(u)
    target = User.objects.exclude(status="deleted").get(pk=pk)
    if last_admin(target):
        raise conflict("The only Administrator cannot delete their own account.")
    if target.status == "pending":
        raise conflict("Cancel the pending invitation instead.")
    target.status = "deleted"
    target.save()
    Token.objects.filter(user=target).delete()
    Membership.objects.filter(user=target).delete()
    reassess(target, u)


def me_get(u, d, q):
    return {"id": u.id, "name": u.name, "email": u.email, "role": u.role}


def me_patch(u, d, q):
    if "email" in d:
        raise bad("The email cannot be changed.", "email")
    u.name = text(d, "name")
    u.save()
    return me_get(u, d, q)


def me_password(u, d, q):
    cur = d.get("current_password")
    if not isinstance(cur, str) or not hash_ok(cur, u.password):
        raise bad("The current password is incorrect.", "current_password")
    check_password(d.get("new_password"), "new_password")
    u.password = make_password(d["new_password"])
    u.save()
    Token.objects.filter(user=u).delete()


# ------------------------------------------------------------ projetos
def project_json(p):
    c, n = stats(Task.objects.filter(project=p))
    return {"id": p.id, "title": p.title, "description": p.description, "start_date": p.start.isoformat(),
            "end_date": p.end.isoformat(), "default_assignee": uref(p.default_assignee), "progress": pct(c, n)}


def projects_list(u, d, q):
    qs = Project.objects.order_by("id")
    if u.role != "admin":
        qs = qs.filter(membership__user=u)
    return [{"id": p.id, "title": p.title} for p in qs]


def projects_create(u, d, q):
    admin_only(u)
    title, start, end = text(d, "title"), date(d, "start_date"), date(d, "end_date")
    check_dates(start, end)
    p = Project.objects.create(title=title, description=text(d, "description", False), start=start, end=end)
    for i, (name, cat) in enumerate(INITIAL):
        Status.objects.create(project=p, name=name, category=cat, order=i, is_default=i == 0,
                              attention=name in ("Blocked", "Awaiting review"))
    return project_json(p), 201


def project_get(u, d, q, pk):
    return project_json(project_for(u, pk)[0])


def project_patch(u, d, q, pk):
    p, _ = project_for(u, pk, "manager")
    if "title" in d:
        p.title = text(d, "title")
    if "description" in d:
        p.description = text(d, "description", False)
    start = date(d, "start_date") if "start_date" in d else p.start
    end = date(d, "end_date") if "end_date" in d else p.end
    check_dates(start, end)
    outside = []
    for kind, model in (("goal", Goal), ("milestone", Milestone), ("task", Task)):
        for it in model.objects.filter(project=p):
            if it.start < start or it.end > end:
                outside.append({"type": kind, "id": it.id, "title": it.title})
    if outside:
        raise bad("Some items would fall outside the project's dates.", "start_date", {"items": outside})
    p.start, p.end = start, end
    if "default_assignee" in d:
        da = ref(User, d, "default_assignee")
        if da and not can_receive(da, p):
            raise bad("This user cannot receive tasks in this project.", "default_assignee")
        p.default_assignee = da
    p.save()
    return project_json(p)


def project_delete(u, d, q, pk):
    admin_only(u)
    Project.objects.get(pk=pk).delete()


def member_add(u, d, q, pk):
    admin_only(u)
    p = Project.objects.get(pk=pk)
    user = ref(User, d, "user", status="active")
    if not user:
        raise bad("user is required.", "user")
    role = choice(d, "role", ROLES)
    if user.role == "admin" or Membership.objects.filter(project=p, user=user).exists():
        raise bad("This user already has access to the project.", "user")
    Membership.objects.create(project=p, user=user, role=role)
    return {"user": uref(user), "role": role}, 201


def members_list(u, d, q, pk):
    p, _ = project_for(u, pk)
    return [{"user": uref(ms.user), "role": ms.role}
            for ms in Membership.objects.filter(project=p).select_related("user").order_by("id")]


def member_patch(u, d, q, pk, uid):
    admin_only(u)
    ms = Membership.objects.select_related("user").get(project_id=pk, user_id=uid)
    ms.role = choice(d, "role", ROLES)
    ms.save()
    reassess(ms.user, u)
    return {"user": uref(ms.user), "role": ms.role}


def member_delete(u, d, q, pk, uid):
    project_for(u, pk, "manager")
    ms = Membership.objects.select_related("user").get(project_id=pk, user_id=uid)
    ms.delete()
    reassess(ms.user, u)


def leave(u, d, q, pk):
    project_for(u, pk)
    ms = Membership.objects.filter(project_id=pk, user=u).first()
    if not ms:
        raise conflict("You are not a participant of this project.")
    ms.delete()
    reassess(u, u)


# ------------------------------------------------------------ metas e marcos
def owner_of(d, p, current=None):
    if "owner" not in d:
        return current
    o = ref(User, d, "owner")
    if o and role_in(o, p) != "manager":
        raise bad("The owner must be a project manager of the project.", "owner")
    return o


def goal_json(g):
    c, n = stats(Task.objects.filter(milestone__goal=g))
    return {"id": g.id, "title": g.title, "description": g.description, "start_date": g.start.isoformat(),
            "end_date": g.end.isoformat(), "owner": uref(g.owner), "progress": pct(c, n),
            "status": goal_status(g), "comment_count": n_comments("goals", g.id)}


def milestone_json(ms):
    c, n = stats(Task.objects.filter(milestone=ms))
    dep = ms.depends_on
    return {"id": ms.id, "title": ms.title, "description": ms.description, "start_date": ms.start.isoformat(),
            "end_date": ms.end.isoformat(), "owner": uref(ms.owner), "progress": pct(c, n),
            "state": milestone_state(ms), "goal": {"id": ms.goal_id, "title": ms.goal.title},
            "depends_on": {"id": dep.id, "title": dep.title} if dep else None,
            "comment_count": n_comments("milestones", ms.id)}


def goal_create(u, d, q, pk):
    p, _ = project_for(u, pk, "manager")
    title, start, end = text(d, "title"), date(d, "start_date"), date(d, "end_date")
    check_dates(start, end, p)
    g = Goal.objects.create(project=p, title=title, description=text(d, "description", False), start=start,
                            end=end, owner=owner_of(d, p))
    return goal_json(g), 201


def goal_get(u, d, q, pk):
    return goal_json(item_for(Goal, u, pk)[0])


def edit_common(it, d, p):
    if "title" in d:
        it.title = text(d, "title")
    if "description" in d:
        it.description = text(d, "description", False)
    start = date(d, "start_date") if "start_date" in d else it.start
    end = date(d, "end_date") if "end_date" in d else it.end
    check_dates(start, end, p)
    it.start, it.end = start, end


def goal_patch(u, d, q, pk):
    g, _ = item_for(Goal, u, pk, "manager")
    edit_common(g, d, g.project)
    g.owner = owner_of(d, g.project, g.owner)
    g.save()
    return goal_json(g)


def goal_delete(u, d, q, pk):
    g, _ = item_for(Goal, u, pk, "manager")
    confirm_children(q, d, [{"type": "milestone", "id": x.id, "title": x.title}
                            for x in Milestone.objects.filter(goal=g)])
    g.delete()


def goal_mark(u, d, q, pk):
    g, _ = item_for(Goal, u, pk, "manager")
    g.marked = True
    g.save()
    return goal_json(g)


def goal_unmark(u, d, q, pk):
    g, _ = item_for(Goal, u, pk, "manager")
    g.marked = False
    g.save()
    return goal_json(g)


def dep_milestone(d, p, me=None, current=None):
    if "depends_on" not in d:
        return current
    dep = ref(Milestone, d, "depends_on", project=p)
    if dep and me and dep.id == me.id:
        raise bad("A milestone cannot depend on itself.", "depends_on")
    return dep


def milestone_create(u, d, q, pk):
    p, _ = project_for(u, pk, "manager")
    title, start, end = text(d, "title"), date(d, "start_date"), date(d, "end_date")
    goal = ref(Goal, d, "goal", project=p)
    if not goal:
        raise bad("A milestone must belong to a goal.", "goal")
    check_dates(start, end, p)
    ms = Milestone.objects.create(project=p, goal=goal, title=title, description=text(d, "description", False),
                                  start=start, end=end, owner=owner_of(d, p), depends_on=dep_milestone(d, p))
    return milestone_json(ms), 201


def milestone_get(u, d, q, pk):
    return milestone_json(item_for(Milestone, u, pk)[0])


def milestone_patch(u, d, q, pk):
    ms, _ = item_for(Milestone, u, pk, "manager")
    edit_common(ms, d, ms.project)
    ms.owner = owner_of(d, ms.project, ms.owner)
    ms.depends_on = dep_milestone(d, ms.project, ms, ms.depends_on)
    ms.save()
    return milestone_json(ms)


def milestone_delete(u, d, q, pk):
    ms, _ = item_for(Milestone, u, pk, "manager")
    confirm_children(q, d, [{"type": "task", **brief(t)} for t in Task.objects.filter(milestone=ms)])
    ms.delete()


# ------------------------------------------------------------ tarefas
def task_json(t):
    subs = t.subtasks.all()
    if subs.exists():
        prog = pct(*stats(subs))
    else:
        prog = 100 if t.status.category == "completed" else 0
    return {"id": t.id, "number": t.number, "title": t.title, "description": t.description,
            "start_date": t.start.isoformat(), "end_date": t.end.isoformat(), "priority": t.priority,
            "effort": t.effort, "assignee": uref(t.assignee),
            "status": {"id": t.status_id, "name": t.status.name, "category": t.status.category},
            "milestone": {"id": t.milestone_id, "title": t.milestone.title},
            "parent": brief(t.parent) if t.parent else None,
            "sprint": {"id": t.sprint_id, "name": t.sprint.name} if t.sprint else None,
            "progress": prog, "comment_count": n_comments("tasks", t.id), "subtask_count": subs.count(),
            "depends_on": [brief(x.on) for x in t.deps.select_related("on")],
            "prerequisite_of": [brief(x.task) for x in t.rdeps.select_related("task")]}


def next_number(p):
    p = Project.objects.select_for_update().get(pk=p.pk)
    p.seq += 1
    p.save(update_fields=["seq"])
    return p.seq


def make_task(p, author, **kw):
    kw.setdefault("status", Status.objects.get(project=p, is_default=True))
    t = Task.objects.create(project=p, number=next_number(p), **kw)
    log(t, author, "created", None, t.title)
    return t


def task_create(u, d, q, pk):
    p, r = project_for(u, pk, "manager", "collaborator")
    title, start, end = text(d, "title"), date(d, "start_date"), date(d, "end_date")
    parent = ref(Task, d, "parent", project=p)
    ms = ref(Milestone, d, "milestone", project=p)
    if parent:
        if parent.parent_id:
            raise bad("A subtask cannot have subtasks.", "parent")
        if ms and ms.id != parent.milestone_id:
            raise bad("A subtask must be in the same milestone as its parent task.", "milestone")
        ms = parent.milestone
    if not ms:
        raise bad("A task must belong to a milestone.", "milestone")
    check_dates(start, end, p)
    if d.get("assignee") is not None:
        assignee = ref(User, d, "assignee")
        if not can_receive(assignee, p):
            raise bad("This user cannot receive tasks in this project.", "assignee")
        if r == "collaborator" and assignee.id != u.id:
            raise denied("A collaborator can assign tasks only to themselves.")
    else:
        assignee = p.default_assignee if p.default_assignee and can_receive(p.default_assignee, p) else None
    t = make_task(p, u, milestone=ms, parent=parent, title=title, description=text(d, "description", False),
                  start=start, end=end, priority=choice(d, "priority", PRIORITIES, "medium"),
                  effort=choice(d, "effort", EFFORTS, "M"), assignee=assignee)
    return task_json(t), 201


def task_get(u, d, q, pk):
    return task_json(item_for(Task, u, pk)[0])


def own_or_free(t, u, r):
    if r == "collaborator" and t.assignee_id not in (None, u.id):
        raise denied("A collaborator can change only the tasks assigned to them or unassigned.")


def set_sprint(t, sprint, u):
    if (sprint.id if sprint else None) == t.sprint_id:
        return
    if sprint and sprint_info(sprint)[0] == "completed":
        raise bad("A completed sprint cannot receive tasks.", "sprint")
    old = t.sprint.name if t.sprint else None
    t.sprint = sprint
    t.save()
    log(t, u, "sprint", old, sprint.name if sprint else None)


def apply_task(t, d, u, r):
    """Valida e aplica uma edição de tarefa, registrando uma entrada de histórico por campo alterado."""
    p = t.project
    own_or_free(t, u, r)
    ch = []

    def put(field, attr, new, show=lambda x: x):
        old = getattr(t, attr)
        if old != new:
            setattr(t, attr, new)
            ch.append((field, show(old), show(new)))

    name = lambda x: x.name if x else None
    if "title" in d:
        put("title", "title", text(d, "title"))
    if "description" in d:
        put("description", "description", text(d, "description", False))
    start = date(d, "start_date") if "start_date" in d else t.start
    end = date(d, "end_date") if "end_date" in d else t.end
    check_dates(start, end, p)
    put("start_date", "start", start, str)
    put("end_date", "end", end, str)
    if "priority" in d:
        put("priority", "priority", choice(d, "priority", PRIORITIES))
    if "effort" in d:
        put("effort", "effort", choice(d, "effort", EFFORTS))
    if "assignee" in d:
        a = ref(User, d, "assignee")
        if a and not can_receive(a, p):
            raise bad("This user cannot receive tasks in this project.", "assignee")
        if r == "collaborator" and a and a.id != u.id:
            raise denied("A collaborator can assign tasks only to themselves.")
        put("assignee", "assignee", a, name)
    if "status" in d:
        st = ref(Status, d, "status", project=p)
        if not st:
            raise bad("status is required.", "status")
        if st.id != t.status_id:
            if t.assignee is None:
                raise bad("A task without an assignee cannot have its status changed.", "status")
            if r == "collaborator" and t.assignee_id != u.id:
                raise denied("A collaborator can change the status only of the tasks assigned to them.")
            if st.category == "completed" and t.status.category != "completed":
                t.completed_on = today()
            put("status", "status", st, name)
    followers = []
    if "parent" in d:
        parent = ref(Task, d, "parent", project=p)
        if parent:
            if parent.id == t.id or parent.parent_id:
                raise bad("A subtask cannot have subtasks, and a task cannot be its own parent.", "parent")
            if t.subtasks.exists():
                raise bad("A task that has subtasks cannot become a subtask.", "parent")
        put("parent", "parent", parent, lambda x: f"#{x.number}" if x else None)
    if "milestone" in d or (t.parent and t.milestone_id != t.parent.milestone_id):
        ms = ref(Milestone, d, "milestone", project=p) if "milestone" in d else None
        if t.parent:
            if ms and ms.id != t.parent.milestone_id:
                raise bad("A subtask cannot be moved to another milestone without its parent task.", "milestone")
            ms = t.parent.milestone
        if not ms:
            raise bad("A task must belong to a milestone.", "milestone")
        if ms.id != t.milestone_id:
            followers = list(t.subtasks.all())
            for s in followers:
                log(s, u, "milestone", s.milestone.title, ms.title)
            put("milestone", "milestone", ms, lambda x: x.title)
    t.save()
    for s in followers:
        s.milestone = t.milestone
        s.save()
    for field, old, new in ch:
        log(t, u, field, old, new)
    if "sprint" in d:
        set_sprint(t, ref(Sprint, d, "sprint", project=p), u)


def task_patch(u, d, q, pk):
    t, r = item_for(Task, u, pk, "manager", "collaborator")
    apply_task(t, d, u, r)
    return task_json(Task.objects.get(pk=t.pk))


def task_delete(u, d, q, pk):
    t, r = item_for(Task, u, pk, "manager", "collaborator")
    own_or_free(t, u, r)
    confirm_children(q, d, [{"type": "subtask", **brief(s)} for s in t.subtasks.all()])
    doomed = [t.id] + list(t.subtasks.values_list("id", flat=True))
    for dep in Dependency.objects.filter(on_id__in=doomed).exclude(task_id__in=doomed).select_related("task", "on"):
        log(dep.task, u, "dependency", f"#{dep.on.number}", None)
    for dep in Dependency.objects.filter(task_id__in=doomed).exclude(on_id__in=doomed).select_related("task", "on"):
        log(dep.on, u, "dependency", f"#{dep.task.number}", None)
    t.delete()


def dependency_add(u, d, q, pk):
    t, r = item_for(Task, u, pk, "manager", "collaborator")
    own_or_free(t, u, r)
    if d.get("prerequisite_of") is not None:
        task, on = ref(Task, d, "prerequisite_of", project=t.project), t
    else:
        task, on = t, ref(Task, d, "depends_on", project=t.project)
    if not task or not on:
        raise bad("depends_on or prerequisite_of is required.", "depends_on")
    if task.id == on.id:
        raise bad("A task cannot depend on itself.", "depends_on")
    if not Dependency.objects.filter(task=task, on=on).exists():
        Dependency.objects.create(task=task, on=on)
        log(task, u, "dependency", None, f"#{on.number}")
        log(on, u, "dependency", None, f"#{task.number}")
    return task_json(Task.objects.get(pk=t.pk))


def dependency_remove(u, d, q, pk, other):
    t, r = item_for(Task, u, pk, "manager", "collaborator")
    own_or_free(t, u, r)
    dep = Dependency.objects.select_related("on").get(task=t, on_id=other)
    log(t, u, "dependency", f"#{dep.on.number}", None)
    log(dep.on, u, "dependency", f"#{t.number}", None)
    dep.delete()


def task_history(u, d, q, pk):
    t, _ = item_for(Task, u, pk)
    return [{"id": h.id, "author": uref(h.author), "at": h.at.isoformat(), "field": h.field, "old": h.old,
             "new": h.new} for h in History.objects.filter(task=t).select_related("author").order_by("at", "id")]


# ------------------------------------------------------------ comentários
KINDS = {"goals": Goal, "milestones": Milestone, "tasks": Task}


def comment_json(c):
    return {"id": c.id, "author": uref(c.author), "text": c.text}


def kind_model(kind):
    if kind not in KINDS:
        raise notfound()
    return KINDS[kind]


def comments_list(u, d, q, kind, pk):
    it, _ = item_for(kind_model(kind), u, pk)
    return [comment_json(c) for c in Comment.objects.filter(kind=kind, item_id=it.id).order_by("id")]


def comments_create(u, d, q, kind, pk):
    it, _ = item_for(kind_model(kind), u, pk)
    c = Comment.objects.create(project=it.project, kind=kind, item_id=it.id, author=u, text=text(d, "text"))
    if kind == "tasks":
        log(it, u, "comment", None, c.text)
    return comment_json(c), 201


def comment_target(u, pk):
    c = Comment.objects.filter(pk=pk).select_related("project", "author").first()
    if not c:
        raise notfound()
    _, r = project_for(u, c.project_id)
    task = Task.objects.filter(pk=c.item_id).first() if c.kind == "tasks" else None
    return c, r, task


def comment_patch(u, d, q, pk):
    c, r, task = comment_target(u, pk)
    if c.author_id != u.id:
        raise denied("Only the author can edit a comment.")
    old, c.text = c.text, text(d, "text")
    c.save()
    if task and old != c.text:
        log(task, u, "comment", old, c.text)
    return comment_json(c)


def comment_delete(u, d, q, pk):
    c, r, task = comment_target(u, pk)
    if c.author_id != u.id and r != "manager":
        raise denied("Only the author or a project manager can delete a comment.")
    if task:
        log(task, u, "comment", c.text, None)
    c.delete()


# ------------------------------------------------------------ status
def status_json(s):
    return {"id": s.id, "name": s.name, "category": s.category, "is_default": s.is_default}


def statuses_list(u, d, q, pk):
    p, _ = project_for(u, pk)
    return [status_json(s) for s in Status.objects.filter(project=p).order_by("order", "id")]


def unique_name(p, name, me=None):
    qs = Status.objects.filter(project=p, name__iexact=name)
    if me:
        qs = qs.exclude(pk=me.pk)
    if qs.exists():
        raise bad("A status with this name already exists in the project.", "name")


def statuses_create(u, d, q, pk):
    p, _ = project_for(u, pk, "manager")
    name = text(d, "name")
    unique_name(p, name)
    s = Status.objects.create(project=p, name=name, category=choice(d, "category", CATEGORIES),
                              order=Status.objects.filter(project=p).count())
    return status_json(s), 201


def status_patch(u, d, q, pk):
    s, _ = item_for(Status, u, pk, "manager")
    if "name" in d:
        name = text(d, "name")
        unique_name(s.project, name, s)
        s.name = name
    if "category" in d:
        cat = choice(d, "category", CATEGORIES)
        if cat == "completed" and s.category != "completed":
            Task.objects.filter(status=s).update(completed_on=today())
        s.category = cat
    s.save()
    return status_json(s)


def status_delete(u, d, q, pk):
    s, _ = item_for(Status, u, pk, "manager")
    if s.is_default:
        raise conflict("The default status cannot be deleted.")
    if Task.objects.filter(status=s).exists():
        raise conflict("A status that has tasks cannot be deleted.")
    s.delete()


def status_default(u, d, q, pk):
    s, _ = item_for(Status, u, pk, "manager")
    Status.objects.filter(project=s.project).update(is_default=False)
    s.is_default = True
    s.save()
    return status_json(s)


def statuses_order(u, d, q, pk):
    p, _ = project_for(u, pk, "manager")
    ids = d.get("order")
    current = set(Status.objects.filter(project=p).values_list("id", flat=True))
    if not isinstance(ids, list) or any(isinstance(i, (dict, list)) for i in ids) or set(ids) != current:
        raise bad("order must list every status of the project exactly once.", "order")
    for i, sid in enumerate(ids):
        Status.objects.filter(pk=sid).update(order=i)
    return statuses_list(u, d, q, pk)


# ------------------------------------------------------------ sprints
def sprint_json(s, full=True):
    st, nums = sprint_info(s)
    out = {"id": s.id, "name": s.name, "start_date": s.start.isoformat(), "end_date": s.end.isoformat(),
           "status": st, "total": nums["total"], "by_category": nums["by_category"],
           "completed": nums["completed"], "counted": nums["counted"], "progress": nums["progress"]}
    if full:
        out["burndown"] = burndown(s)
    return out


def sprint_dates(d, p, me=None):
    start = date(d, "start_date") if (not me or "start_date" in d) else me.start
    end = date(d, "end_date") if (not me or "end_date" in d) else me.end
    check_dates(start, end)
    qs = Sprint.objects.filter(project=p, start__lte=end, end__gte=start)
    if me:
        qs = qs.exclude(pk=me.pk)
    if qs.exists():
        raise bad("The sprints of a project cannot overlap in dates.", "start_date")
    return start, end


def sprints_create(u, d, q, pk):
    p, _ = project_for(u, pk, "manager")
    name = text(d, "name")
    start, end = sprint_dates(d, p)
    return sprint_json(Sprint.objects.create(project=p, name=name, start=start, end=end)), 201


def sprint_get(u, d, q, pk):
    return sprint_json(item_for(Sprint, u, pk)[0])


def sprint_patch(u, d, q, pk):
    s, _ = item_for(Sprint, u, pk, "manager")
    if sprint_info(s)[0] == "completed":
        raise conflict("A completed sprint cannot be edited.")
    if "name" in d:
        s.name = text(d, "name")
    s.start, s.end = sprint_dates(d, s.project, s)
    s.save()
    return sprint_json(s)


def sprint_delete(u, d, q, pk):
    s, _ = item_for(Sprint, u, pk, "manager")
    for t in Task.objects.filter(sprint=s):
        set_sprint(t, None, u)
    s.delete()


def open_tasks(qs):
    return qs.filter(status__category__in=["unstarted", "started"])


def sprint_transfer(u, d, q, pk):
    s, _ = item_for(Sprint, u, pk, "manager")
    target = ref(Sprint, d, "target", project=s.project)
    if not target or target.id == s.id:
        raise bad("target must be another sprint of the project.", "target")
    if sprint_info(target)[0] == "completed":
        raise bad("Tasks cannot be transferred to a completed sprint.", "target")
    s.snapshot = sprint_numbers(s)
    s.save()
    for t in open_tasks(Task.objects.filter(sprint=s)):
        set_sprint(t, target, u)
    return sprint_json(s)


def sprint_add_milestone(u, d, q, pk):
    s, _ = item_for(Sprint, u, pk, "manager")
    ms = ref(Milestone, d, "milestone", project=s.project)
    if not ms:
        raise bad("milestone is required.", "milestone")
    if sprint_info(s)[0] == "completed":
        raise bad("A completed sprint cannot receive tasks.", "milestone")
    for t in open_tasks(Task.objects.filter(milestone=ms)):
        set_sprint(t, s, u)
    return sprint_json(s)


# ------------------------------------------------------------ consultas
def summary(u, d, q, pk):
    p, _ = project_for(u, pk, "manager")
    goals = list(Goal.objects.filter(project=p))
    groups = {}
    for ms in Milestone.objects.filter(project=p).order_by("id"):
        groups.setdefault(milestone_state(ms), []).append({"id": ms.id, "title": ms.title})
    c, n = stats(Task.objects.filter(project=p))
    attention = open_tasks(Task.objects.filter(project=p, status__attention=True))
    return {
        "goals": {"achieved": sum(goal_status(g) == "achieved" for g in goals), "total": len(goals)},
        "milestones": {"completed": len(groups.get("completed", [])), "total": sum(map(len, groups.values()))},
        "tasks": {"completed": c, "counted": n}, "progress": pct(c, n),
        "milestones_by_state": [{"state": k, "milestones": v} for k, v in groups.items()],
        "attention": [brief(t) for t in attention.order_by("number")],
        "sprints": [sprint_json(s, False) for s in Sprint.objects.filter(project=p).order_by("start")],
        "team": [{"user": uref(ms.user), "role": ms.role}
                 for ms in Membership.objects.filter(project=p).select_related("user").order_by("id")],
    }


def overview(u, d, q, pk):
    p, _ = project_for(u, pk)
    goals, counts = [], {}
    for g in Goal.objects.filter(project=p).order_by("id"):
        gj = goal_json(g)
        counts[gj["status"]] = counts.get(gj["status"], 0) + 1
        gj["milestones"] = [milestone_json(ms) for ms in
                            Milestone.objects.filter(goal=g).select_related("goal", "depends_on", "owner").order_by("id")]
        goals.append(gj)
    return {"counts": [{"status": k, "total": v} for k, v in counts.items()], "goals": goals}


def card(t):
    return {"id": t.id, "number": t.number, "title": t.title, "priority": t.priority, "effort": t.effort,
            "milestone": {"id": t.milestone_id, "title": t.milestone.title}, "subtask_count": t.subtasks.count(),
            "status": {"id": t.status_id, "name": t.status.name}, "assignee": uref(t.assignee),
            "end_date": t.end.isoformat(), "start_date": t.start.isoformat()}


def top_tasks(p):
    return Task.objects.filter(project=p, parent=None).select_related("milestone", "status", "assignee", "sprint")


def board(u, d, q, pk):
    p, _ = project_for(u, pk)
    by = q.get("group_by", "status")
    if by not in ("status", "assignee", "sprint"):
        raise bad("group_by must be status, assignee or sprint.", "group_by")
    tasks = list(top_tasks(p).order_by("number"))
    if by == "status":
        return [{"column": {"id": s.id, "name": s.name}, "tasks": [card(t) for t in tasks if t.status_id == s.id]}
                for s in Status.objects.filter(project=p).order_by("order", "id")]
    cols, none = {}, []
    for t in tasks:
        key = t.assignee if by == "assignee" else t.sprint
        if key is None:
            none.append(card(t))
        else:
            label = uref(key) if by == "assignee" else {"id": key.id, "name": key.name}
            cols.setdefault(key.id, {"column": label, "tasks": []})["tasks"].append(card(t))
    return list(cols.values()) + [{"column": None, "tasks": none}]


def task_list(u, d, q, pk):
    p, _ = project_for(u, pk)
    order = q.get("ordering", "id")
    keys = {"id": lambda t: t.number, "end_date": lambda t: (t.end, t.number),
            "priority": lambda t: (-["low", "medium", "high", "urgent"].index(t.priority), t.number),
            "status": lambda t: (t.status.order, t.number)}
    if order not in keys:
        raise bad("ordering must be id, end_date, priority or status.", "ordering")
    return [card(t) for t in sorted(top_tasks(p), key=keys[order])]


def tree(u, d, q, pk):
    p, _ = project_for(u, pk)

    def node(t):
        return {"id": t.id, "number": t.number, "title": t.title, "assignee": uref(t.assignee),
                "status": {"id": t.status_id, "name": t.status.name}, "priority": t.priority, "effort": t.effort,
                "subtasks": [node(s) for s in t.subtasks.select_related("status", "assignee").order_by("number")]}
    return [node(t) for t in top_tasks(p).order_by("number")]


def schedule_get(u, d, q, pk):
    p, _ = project_for(u, pk)
    return [{"id": t.id, "number": t.number, "title": t.title, "start_date": t.start.isoformat(),
             "end_date": t.end.isoformat(), "depends_on": [brief(x.on) for x in t.deps.select_related("on")]}
            for t in top_tasks(p).order_by("start", "number")]


def schedule_post(u, d, q, pk):
    p, r = project_for(u, pk, "manager", "collaborator")
    items = d.get("items")
    if not isinstance(items, list) or not items:
        raise bad("items is required.", "items")
    pairs, forbidden, invalid = [], [], []
    for it in items:
        if not isinstance(it, dict):
            raise bad("items is invalid.", "items")
        t = ref(Task, it, "task", project=p)
        if not t:
            raise bad("task is required.", "items")
        pairs.append((t, {k: it[k] for k in ("start_date", "end_date") if k in it}))
        if r == "collaborator" and t.assignee_id not in (None, u.id):
            forbidden.append(brief(t))
    if forbidden:
        raise Err(403, "permission_denied", "You cannot reschedule some of these tasks.", details={"tasks": forbidden})
    for t, change in pairs:
        try:
            start = date(change, "start_date") if "start_date" in change else t.start
            end = date(change, "end_date") if "end_date" in change else t.end
            check_dates(start, end, p)
        except Err as e:
            invalid.append({**brief(t), "reason": e.msg})
    if invalid:
        raise bad("Some tasks cannot be rescheduled.", "items", {"tasks": invalid})
    for t, change in pairs:
        apply_task(t, change, u, r)
    return schedule_get(u, d, q, pk)


def my_work(u, d, q, pk):
    p, _ = project_for(u, pk, "manager", "collaborator")
    mine = Task.objects.filter(project=p, assignee=u).select_related("status", "parent").order_by("number")
    h = today()
    sections = {"overdue": [], "upcoming": [], "other": []}
    done = 0
    for t in mine:
        if t.status.category == "completed":
            done += 1
        if t.status.category in ("completed", "cancelled"):
            continue
        key = "overdue" if t.end < h else "upcoming" if t.start > h else "other"
        sections[key].append({**brief(t), "parent": brief(t.parent) if t.parent else None})
    pending = sum(map(len, sections.values()))
    return {**sections, "counters": {"assigned": mine.count(), "pending": pending, "completed": done}}


# ------------------------------------------------------------ cópia
def copy_tasks(tasks, dest_ms, u, parent_map):
    """Copia tarefas (pais antes dos filhos) para o marco de destino. Devolve {id original: cópia}."""
    p = dest_ms.project
    for t in tasks:
        parent_map[t.id] = make_task(p, u, milestone=dest_ms, parent=parent_map.get(t.parent_id), title=t.title,
                                     description=t.description, start=t.start, end=t.end, priority=t.priority,
                                     effort=t.effort)
    for dep in Dependency.objects.filter(task_id__in=list(parent_map), on_id__in=list(parent_map)):
        Dependency.objects.create(task=parent_map[dep.task_id], on=parent_map[dep.on_id])
    return parent_map


def check_copy(items, p):
    outside = [{"type": k, "id": it.id, "title": it.title} for k, it in items
               if it.start < p.start or it.end > p.end]
    if outside:
        raise bad("Some copied dates would fall outside the destination project's dates.", "non_field",
                  {"items": outside})


def task_copy(u, d, q, pk):
    admin_only(u)
    t = Task.objects.get(pk=pk)
    if t.parent_id:
        raise bad("A subtask cannot be copied without its parent task.", "non_field")
    dest = ref(Milestone, d, "milestone")
    if not dest:
        raise bad("milestone is required.", "milestone")
    tasks = [t] + list(t.subtasks.order_by("number"))
    check_copy([("task", x) for x in tasks], dest.project)
    return task_json(copy_tasks(tasks, dest, u, {})[t.id]), 201


def milestone_copy(u, d, q, pk):
    admin_only(u)
    ms = Milestone.objects.get(pk=pk)
    goal = ref(Goal, d, "goal")
    if not goal:
        raise bad("goal is required.", "goal")
    tasks = list(Task.objects.filter(milestone=ms).order_by("parent_id", "number"))
    tasks.sort(key=lambda t: (t.parent_id is not None, t.number))
    check_copy([("milestone", ms)] + [("task", x) for x in tasks], goal.project)
    new = Milestone.objects.create(project=goal.project, goal=goal, title=ms.title, description=ms.description,
                                   start=ms.start, end=ms.end)
    copy_tasks(tasks, new, u, {})
    return milestone_json(new), 201
