from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.urls import reverse
from rehearsal_planner.mixins import DataMixin
from django.db.models import Count, F, Q
from django.db import OperationalError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import SORTS, RehearsalFilterForm, RehearsalForm
from .models import Band, Rehearsal


def rehearsal_queryset(filters):
    queryset = Rehearsal.objects.all()
    if filters.get("date"):
        queryset = queryset.for_date(filters["date"])
    if filters.get("room"):
        queryset = queryset.filter(room=filters["room"])
    if filters.get("band"):
        queryset = queryset.filter(band=filters["band"])
    status = filters.get("status")
    if status:
        queryset = queryset.filter(status=status)
    if filters.get("q"):
        queryset = queryset.filter(
            Q(band__name__icontains=filters["q"]) | Q(room__name__icontains=filters["q"]),
        )
    return queryset.order_by(*SORTS.get(filters.get("sort"), SORTS["recent"]))


class RehearsalListView(DataMixin, LoginRequiredMixin, ListView):
    template_name = "rehearsals/rehearsal_list.html"
    context_object_name = "rehearsals"
    page_title = "Репетиции"
    paginate_by = 5

    def get_queryset(self):
        self.filter_form = RehearsalFilterForm(self.request.GET or None)
        qs = visible_rehearsals(self.request.user)
        if self.filter_form.is_bound:
            qs = rehearsal_queryset(self.filter_form.cleaned_data).filter(
                pk__in=qs) if self.filter_form.is_valid() else qs.none()
        return qs.annotate(band_name=F("band__name"), room_name=F("room__name"))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        return context


class RehearsalDetailView(DataMixin, LoginRequiredMixin, DetailView):
    template_name = "rehearsals/rehearsal_detail.html"
    context_object_name = "rehearsal"
    pk_url_kwarg = "rehearsal_id"
    page_title = "Репетиция"

    def get_queryset(self):
        return visible_rehearsals(self.request.user).select_related("room", "band", "owner")


def visible_rehearsals(user):
    qs = Rehearsal.objects.all()
    return qs if user.is_superuser else qs.filter(owner=user)


def statistics(request):
    stats = Band.objects.annotate(
        band_name=F("name"),
        rehearsals_count=Count("rehearsals", filter=Q(rehearsals__status=Rehearsal.Status.ACTIVE)),
    ).order_by("-rehearsals_count", "name", "pk")
    totals = Rehearsal.objects.aggregate(
        total=Count("pk", filter=Q(status=Rehearsal.Status.ACTIVE)),
        cancelled=Count("pk", filter=Q(status=Rehearsal.Status.CANCELLED)),
        completed=Count("pk", filter=Q(status=Rehearsal.Status.COMPLETED)),
    )
    return render(request, "rehearsals/statistics.html", {"statistics": stats, "totals": totals})


class RehearsalFormMixin(DataMixin, LoginRequiredMixin):
    model = Rehearsal
    form_class = RehearsalForm
    template_name = "rehearsals/rehearsal_form.html"
    pk_url_kwarg = "rehearsal_id"

    def get_success_url(self):
        return reverse("rehearsals:rehearsal_detail", kwargs={"rehearsal_id": self.object.pk})

    def post(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                return super().post(request, *args, **kwargs)
        except OperationalError as error:
            if "locked" not in str(error).lower():
                raise
            form = self.get_form()
            form.add_error(None, "База занята. Повторите попытку.")
            return self.form_invalid(form)


class RehearsalCreateView(RehearsalFormMixin, CreateView):
    page_title = "Новая репетиция"

    def get_initial(self):
        return {"rehearsal_date": timezone.localdate()}

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class RehearsalUpdateView(RehearsalFormMixin, UpdateView):
    page_title = "Редактирование репетиции"

    def get_queryset(self):
        return visible_rehearsals(self.request.user)

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.save(update_fields=form.Meta.fields)
        return redirect(self.get_success_url())


@login_required
@require_POST
def rehearsal_cancel(request, rehearsal_id):
    rehearsal = get_object_or_404(visible_rehearsals(request.user), pk=rehearsal_id)
    Rehearsal.objects.active().filter(pk=rehearsal.pk).update(status=Rehearsal.Status.CANCELLED)
    return redirect("rehearsals:rehearsal_detail", rehearsal_id=rehearsal.pk)
