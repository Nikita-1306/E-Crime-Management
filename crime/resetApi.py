from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
from django.contrib.auth.models import User

@csrf_exempt
def reset_password(request):
    if request.method != "POST":
        return JsonResponse({"status":"error","message":"Invalid method"}, status=405)

    if request.content_type == "application/json":
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"status":"error","message":"Invalid JSON"}, status=400)
    else:
        data = request.POST

    username = (data.get("username") or "").strip()
    new_password = data.get("new_password")

    if not username or not new_password:
        return JsonResponse({"status":"error","message":"Username and password required"}, status=400)

    qs = User.objects.filter(email=username)
    if not qs.exists():
        return JsonResponse({"status":"error","message":"User not found"}, status=404)
    if qs.count() > 1:
        return JsonResponse({"status": "error","message": "Multiple users found with this username — contact admin"}, status=409)

    user = qs.first()
    user.set_password(new_password)
    user.save()

    return JsonResponse({"status":"success","message":"Password updated successfully"})
