from django.db import models as m

C = m.CASCADE
N = m.SET_NULL


class Org(m.Model):
    name = m.CharField(max_length=200)


class User(m.Model):
    name = m.CharField(max_length=200, blank=True)
    email = m.CharField(max_length=200, unique=True)
    password = m.CharField(max_length=200, blank=True)
    role = m.CharField(max_length=20)
    status = m.CharField(max_length=20)


class Token(m.Model):
    key = m.CharField(max_length=80, unique=True)
    user = m.ForeignKey(User, C)


class Invitation(m.Model):
    user = m.ForeignKey(User, C)
    inviter = m.ForeignKey(User, C, related_name="+")
    token = m.CharField(max_length=80, unique=True)
    role = m.CharField(max_length=20)
    projects = m.JSONField(default=list)
    used = m.BooleanField(default=False)
    was_deleted = m.BooleanField(default=False)


class Project(m.Model):
    title = m.CharField(max_length=200)
    description = m.TextField(blank=True)
    start = m.DateField()
    end = m.DateField()
    default_assignee = m.ForeignKey(User, N, null=True, related_name="+")
    seq = m.IntegerField(default=0)


class Membership(m.Model):
    project = m.ForeignKey(Project, C)
    user = m.ForeignKey(User, C)
    role = m.CharField(max_length=20)


class Status(m.Model):
    project = m.ForeignKey(Project, C)
    name = m.CharField(max_length=100)
    category = m.CharField(max_length=20)
    order = m.IntegerField()
    is_default = m.BooleanField(default=False)
    attention = m.BooleanField(default=False)


class Goal(m.Model):
    project = m.ForeignKey(Project, C)
    title = m.CharField(max_length=200)
    description = m.TextField(blank=True)
    start = m.DateField()
    end = m.DateField()
    owner = m.ForeignKey(User, N, null=True, related_name="+")
    marked = m.BooleanField(default=False)


class Milestone(m.Model):
    project = m.ForeignKey(Project, C)
    goal = m.ForeignKey(Goal, C)
    title = m.CharField(max_length=200)
    description = m.TextField(blank=True)
    start = m.DateField()
    end = m.DateField()
    owner = m.ForeignKey(User, N, null=True, related_name="+")
    depends_on = m.ForeignKey("self", N, null=True, related_name="+")


class Sprint(m.Model):
    project = m.ForeignKey(Project, C)
    name = m.CharField(max_length=200)
    start = m.DateField()
    end = m.DateField()
    snapshot = m.JSONField(null=True)


class Task(m.Model):
    project = m.ForeignKey(Project, C)
    milestone = m.ForeignKey(Milestone, C)
    parent = m.ForeignKey("self", C, null=True, related_name="subtasks")
    number = m.IntegerField()
    title = m.CharField(max_length=200)
    description = m.TextField(blank=True)
    start = m.DateField()
    end = m.DateField()
    priority = m.CharField(max_length=20)
    effort = m.CharField(max_length=5)
    assignee = m.ForeignKey(User, N, null=True, related_name="+")
    status = m.ForeignKey(Status, C)
    sprint = m.ForeignKey(Sprint, N, null=True)
    completed_on = m.DateField(null=True)


class Dependency(m.Model):
    task = m.ForeignKey(Task, C, related_name="deps")
    on = m.ForeignKey(Task, C, related_name="rdeps")


class Comment(m.Model):
    project = m.ForeignKey(Project, C)
    kind = m.CharField(max_length=20)
    item_id = m.IntegerField()
    author = m.ForeignKey(User, C)
    text = m.TextField()


class History(m.Model):
    task = m.ForeignKey(Task, C)
    author = m.ForeignKey(User, C)
    at = m.DateTimeField()
    field = m.CharField(max_length=30)
    old = m.TextField(null=True)
    new = m.TextField(null=True)
