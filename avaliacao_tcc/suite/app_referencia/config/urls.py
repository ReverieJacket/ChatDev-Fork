from django.urls import path

from core import views as v
from core.base import err_response, notfound, route

A = "api/"
urlpatterns = [
    path(A + "setup/", route(auth=False, POST=v.setup)),
    path(A + "login/", route(auth=False, POST=v.login)),
    path(A + "activate/<str:token>/", route(auth=False, POST=v.activate)),
    path(A + "invitations/", route(POST=v.invite)),
    path(A + "invitations/<int:pk>/", route(DELETE=v.invitation_delete)),
    path(A + "invitations/<int:pk>/link/", route(GET=v.invitation_link)),
    path(A + "users/", route(GET=v.users_list)),
    path(A + "users/<int:pk>/", route(PATCH=v.user_patch, DELETE=v.user_delete)),
    path(A + "me/", route(GET=v.me_get, PATCH=v.me_patch)),
    path(A + "me/password/", route(POST=v.me_password)),
    path(A + "projects/", route(GET=v.projects_list, POST=v.projects_create)),
    path(A + "projects/<int:pk>/", route(GET=v.project_get, PATCH=v.project_patch, DELETE=v.project_delete)),
    path(A + "projects/<int:pk>/members/", route(GET=v.members_list, POST=v.member_add)),
    path(A + "projects/<int:pk>/members/<int:uid>/", route(PATCH=v.member_patch, DELETE=v.member_delete)),
    path(A + "projects/<int:pk>/leave/", route(POST=v.leave)),
    path(A + "projects/<int:pk>/goals/", route(POST=v.goal_create)),
    path(A + "goals/<int:pk>/", route(GET=v.goal_get, PATCH=v.goal_patch, DELETE=v.goal_delete)),
    path(A + "goals/<int:pk>/mark/", route(POST=v.goal_mark, DELETE=v.goal_unmark)),
    path(A + "projects/<int:pk>/milestones/", route(POST=v.milestone_create)),
    path(A + "milestones/<int:pk>/", route(GET=v.milestone_get, PATCH=v.milestone_patch, DELETE=v.milestone_delete)),
    path(A + "milestones/<int:pk>/copy/", route(POST=v.milestone_copy)),
    path(A + "projects/<int:pk>/tasks/", route(POST=v.task_create)),
    path(A + "tasks/<int:pk>/", route(GET=v.task_get, PATCH=v.task_patch, DELETE=v.task_delete)),
    path(A + "tasks/<int:pk>/dependencies/", route(POST=v.dependency_add)),
    path(A + "tasks/<int:pk>/dependencies/<int:other>/", route(DELETE=v.dependency_remove)),
    path(A + "tasks/<int:pk>/history/", route(GET=v.task_history)),
    path(A + "tasks/<int:pk>/copy/", route(POST=v.task_copy)),
    path(A + "<str:kind>/<int:pk>/comments/", route(GET=v.comments_list, POST=v.comments_create)),
    path(A + "comments/<int:pk>/", route(PATCH=v.comment_patch, DELETE=v.comment_delete)),
    path(A + "projects/<int:pk>/statuses/", route(GET=v.statuses_list, POST=v.statuses_create)),
    path(A + "projects/<int:pk>/statuses/order/", route(POST=v.statuses_order)),
    path(A + "statuses/<int:pk>/", route(PATCH=v.status_patch, DELETE=v.status_delete)),
    path(A + "statuses/<int:pk>/default/", route(POST=v.status_default)),
    path(A + "projects/<int:pk>/sprints/", route(POST=v.sprints_create)),
    path(A + "sprints/<int:pk>/", route(GET=v.sprint_get, PATCH=v.sprint_patch, DELETE=v.sprint_delete)),
    path(A + "sprints/<int:pk>/transfer/", route(POST=v.sprint_transfer)),
    path(A + "sprints/<int:pk>/add-milestone/", route(POST=v.sprint_add_milestone)),
    path(A + "projects/<int:pk>/summary/", route(GET=v.summary)),
    path(A + "projects/<int:pk>/overview/", route(GET=v.overview)),
    path(A + "projects/<int:pk>/board/", route(GET=v.board)),
    path(A + "projects/<int:pk>/list/", route(GET=v.task_list)),
    path(A + "projects/<int:pk>/tree/", route(GET=v.tree)),
    path(A + "projects/<int:pk>/schedule/", route(GET=v.schedule_get, POST=v.schedule_post)),
    path(A + "projects/<int:pk>/my-work/", route(GET=v.my_work)),
]


def handler404(request, exception=None):
    return err_response(notfound())
