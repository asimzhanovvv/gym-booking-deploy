"""Admin panel (/admin): CRUD for every table, search, filters · Bakhyt (roles) + Ruslan (data)"""
from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

# Ruslan (week 13): admin panel with our name and a link back to the site
admin.site.site_header = "QUAT gym · administration"
admin.site.site_title = "QUAT gym admin"
admin.site.index_title = "Tables of the Gym Booking System"
admin.site.site_url = "/staff/"

from .models import AiAdvice, WeightLog, FlameEvent, LoginAttempt, Notification, WaitlistEntry, Booking, ClassSession, GymVisit, MemberProfile, Membership, MembershipPlan, Payment, Trainer


@admin.register(MembershipPlan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "duration_days", "visits_limit", "is_active")
    list_editable = ("price", "is_active")


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "start_date", "end_date", "status")
    list_filter = ("status", "plan")
    search_fields = ("user__username", "user__first_name", "user__last_name")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("membership", "amount", "method", "status", "paid_at")


@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = ("full_name", "specialization", "phone", "user")
    search_fields = ("full_name", "specialization")


@admin.register(ClassSession)
class SessionAdmin(admin.ModelAdmin):
    list_display = ("class_name", "trainer", "room", "start_time", "capacity", "free_places")
    list_filter = ("class_name", "trainer")
    search_fields = ("class_name", "trainer__full_name", "room")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and "capacity" in form.changed_data:        # Radmir: bigger class -> people from the queue
            from .services import promote_waitlist
            promote_waitlist(obj.pk)


class BookingForm(forms.ModelForm):
    """Ruslan: friendly message instead of a database error for a double booking."""
    class Meta:
        model = Booking
        fields = "__all__"

    def clean(self):
        data = super().clean()
        status = data.get("status", self.instance.status)
        user = data.get("user", self.instance.user_id and self.instance.user)
        session = data.get("session", self.instance.session_id and self.instance.session)
        if status != "cancelled" and user and session:
            other = Booking.objects.filter(user=user, session=session).exclude(status="cancelled")
            if self.instance.pk:
                other = other.exclude(pk=self.instance.pk)
            if other.exists():
                raise forms.ValidationError(
                    "This member already has an active booking for this class "
                    f"(booking #{other.first().pk}). Only one active booking per class is allowed.")
        return data


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    form = BookingForm

    def get_changelist_form(self, request, **kwargs):
        kwargs.setdefault("form", BookingForm)
        return super().get_changelist_form(request, **kwargs)

    list_display = ("id", "user", "session", "status", "booked_at", "cancelled_at")
    list_filter = ("status", "session__class_name")
    search_fields = ("user__username", "session__class_name")
    list_editable = ("status",)       # trainer/admin marks attended / no-show


@admin.register(MemberProfile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "phone", "gender", "height_cm", "weight_kg", "goal")
    list_filter = ("role", "gender", "goal")
    list_editable = ("role",)             # Bakhyt: admin gives a role (member / trainer / reception)
    search_fields = ("user__username", "phone")


@admin.register(GymVisit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ("user", "day", "checked_at", "checked_by", "membership")
    list_filter = ("day",)
    search_fields = ("user__username",)


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    """Bakhyt: every login try. Read only. Action "Unlock" lets a locked email log in again at once."""
    list_display = ("username", "success", "ip", "created_at", "note")
    list_filter = ("success",)
    search_fields = ("username", "ip")
    readonly_fields = ("username", "ip", "success", "note", "created_at")
    actions = ["unlock"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Unlock these emails (start the count again)")
    def unlock(self, request, queryset):
        names = set(queryset.values_list("username", flat=True))
        for name in names:
            LoginAttempt.objects.create(username=name, success=True, note=f"unlocked by {request.user.username}")
        self.message_user(request, f"Unlocked: {', '.join(sorted(names))}")


# ---------------------------------------------------------------- Ruslan (week 13): users with role in one screen
class ProfileInline(admin.StackedInline):
    model = MemberProfile
    can_delete = False
    fields = ("role", "phone", "must_change_password", "gender", "height_cm", "weight_kg", "goal")


admin.site.unregister(User)


@admin.register(User)
class GymUserAdmin(UserAdmin):
    inlines = [ProfileInline]
    list_display = ("username", "first_name", "last_name", "role", "is_active", "last_login")
    list_filter = ("profile__role", "is_active", "is_staff")
    search_fields = ("username", "first_name", "last_name", "profile__phone")

    @admin.display(description="role", ordering="profile__role")
    def role(self, obj):
        return getattr(getattr(obj, "profile", None), "role", "-")


@admin.register(WaitlistEntry)
class WaitlistAdmin(admin.ModelAdmin):
    list_display = ("session", "user", "status", "created_at", "changed_at")
    list_filter = ("status", "session__class_name")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "text", "created_at", "read_at")
    list_filter = ("kind",)


@admin.register(FlameEvent)
class FlameAdmin(admin.ModelAdmin):
    """Bakhyt: flames history (gamification). Rows are created by the system, read only."""
    list_display = ("user", "kind", "amount", "day", "created_at")
    list_filter = ("kind", "day")
    search_fields = ("user__username",)
    readonly_fields = ("user", "kind", "amount", "day", "booking", "created_at")


@admin.register(WeightLog)
class WeightAdmin(admin.ModelAdmin):
    list_display = ("user", "day", "weight_kg")
    search_fields = ("user__username",)


@admin.register(AiAdvice)
class AiAdviceAdmin(admin.ModelAdmin):
    """Radmir: what the AI coach answered (to check quality and safety)."""
    list_display = ("user", "lang", "goal", "model_name", "created_at")
    list_filter = ("lang", "goal")
    readonly_fields = ("user", "lang", "goal", "text", "model_name", "created_at")
