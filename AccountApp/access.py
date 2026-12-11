from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.utils.decorators import method_decorator


class StaffPermissionMixin:
    permission_required = None

    @method_decorator(staff_member_required)
    def dispatch(self, request, *args, **kwargs):
        view = permission_required(self.permission_required, raise_exception=True)(super().dispatch)
        return view(request, *args, **kwargs)
