from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render


def _list(request, model, title, new_url, edit_url, cols):
    q = request.GET.get('q', '')
    rows = model.objects.order_by('code')
    if q:
        rows = rows.filter(Q(code__icontains=q) | Q(name__icontains=q))
    return render(request, 'erp/master_list.html', dict(rows=rows[:200], q=q, title=title,
                  new_url=new_url, edit_url=edit_url, cols=cols))


def _edit(request, model, form_cls, pk, title, back):
    obj = get_object_or_404(model, pk=pk) if pk else None
    form = form_cls(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        o = form.save(commit=False)
        if not obj:
            o.created_by = request.user
        o.updated_by = request.user
        o.save()
        messages.success(request, '저장했습니다.')
        return redirect(back)
    return render(request, 'erp/form.html', dict(form=form, title=title))
