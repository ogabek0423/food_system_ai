from django.shortcuts import render, redirect
from django.conf import settings
from .utils import detect_food
from .models import Food
from fpdf import FPDF
import os
import uuid
import base64
from django.core.files.base import ContentFile
from datetime import datetime

# -----------------------
# PDF generatsiya funksiyasi
# -----------------------
def generate_pdf(cart_list, total, pdf_path):
    pdf = FPDF()
    pdf.add_page()


    pdf.set_font("Arial", "B", 20)
    pdf.set_text_color(44, 62, 80)  # To'q ko'k rang
    pdf.cell(0, 15, "RESTO-BAR CHECK", ln=1, align="C")


    pdf.set_font("Arial", "I", 10)
    pdf.set_text_color(127, 140, 141)
    current_time = datetime.now().strftime("%d.%m.%Y %H:%M")
    pdf.cell(0, 5, f"Sana: {current_time}", ln=1, align="C")
    pdf.ln(10)


    pdf.set_fill_color(52, 152, 219)  # Moviy rang
    pdf.set_text_color(255, 255, 255)  # Oq yozuv
    pdf.set_font("Arial", "B", 11)


    pdf.cell(100, 10, " Taom nomi", border=0, ln=0, fill=True)
    pdf.cell(30, 10, "Soni", border=0, ln=0, align="C", fill=True)
    pdf.cell(60, 10, "Summa (so'm) ", border=0, ln=1, align="R", fill=True)


    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", size=10)

    fill = False
    for item in cart_list:

        pdf.set_fill_color(245, 245, 245)

        pdf.cell(100, 10, f" {item['food'].title}", border="B", ln=0, fill=fill)
        pdf.cell(30, 10, f"{item['count']}", border="B", ln=0, align="C", fill=fill)
        pdf.cell(60, 10, f"{item['subtotal']:,} ", border="B", ln=1, align="R", fill=fill)
        fill = not fill


    pdf.ln(5)
    pdf.set_font("Arial", "B", 14)
    pdf.set_text_color(44, 62, 80)
    pdf.cell(130, 12, "UMUMIY HISOB:", border=0, ln=0, align="R")
    pdf.set_fill_color(231, 76, 60)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(60, 12, f"{total:,} so'm ", border=0, ln=1, align="R", fill=True)


    pdf.ln(15)
    pdf.set_font("Arial", "I", 9)
    pdf.set_text_color(149, 165, 166)
    pdf.cell(0, 5, "Xaridingiz uchun rahmat!", ln=1, align="C")
    pdf.cell(0, 5, "Tashrifingizdan mamnunmiz.", ln=1, align="C")

    pdf.output(pdf_path)

# -----------------------
# Foydalanuvchi tomonidan yuklangan fayl rasm ekanligini tekshirish
# -----------------------
MAX_SIZE = 5 * 1024 * 1024  # 5 MB

def is_valid_image(file):
    return file.content_type.startswith("image") and file.size <= MAX_SIZE

# -----------------------
# Asosiy sahifa
# -----------------------
def main_page(request):
    return render(request, "main.html")

# -----------------------
# Single price (1 ta taom)
# -----------------------
def single_price(request):
    context = {}

    if request.method == "POST":

        # Kamera rasm yoki fayl
        camera_image = request.POST.get("camera_image")
        image_file = request.FILES.get("image")

        image = None

        # Kamera orqali olingan rasm
        if camera_image:
            try:
                format, imgstr = camera_image.split(';base64,')
                ext = format.split('/')[-1]
                file_name = f"{uuid.uuid4()}.{ext}"
                image = ContentFile(base64.b64decode(imgstr), name=file_name)
            except Exception:
                context["error"] = "Kamera rasmni olishda xatolik yuz berdi."
                return render(request, "single_price.html", context)

        # Fayl orqali yuklangan rasm
        elif image_file:
            if not is_valid_image(image_file):
                context["error"] = "Faqat 5MB gacha bo‘lgan rasm fayllar yuklash mumkin!"
                return render(request, "single_price.html", context)
            image = image_file

        else:
            context["error"] = "Rasm yuklanmadi!"
            return render(request, "single_price.html", context)

        # Faylni vaqtincha saqlash
        path = os.path.join(settings.MEDIA_ROOT, image.name)
        with open(path, "wb+") as f:
            for chunk in image.chunks():
                f.write(chunk)

        # AI aniqlash
        try:
            detected = detect_food(path)
        except Exception:
            context["error"] = "Rasmni aniqlashda xatolik yuz berdi. Iltimos, boshqa rasm yuklang."
            if os.path.exists(path):
                os.remove(path)
            return render(request, "single_price.html", context)

        if detected:
            food_name = detected[0].strip().lower()
            food = Food.objects.filter(name=food_name).first()
            if food:
                context["food"] = food
            else:
                context["error"] = f"'{food_name}' nomli taom bazada topilmadi."
        else:
            context["error"] = "Taom aniqlanmadi. Rasm sifatini tekshiring."

        # Faylni o'chirish
        if os.path.exists(path):
            os.remove(path)

    return render(request, "single_price.html", context)

# -----------------------
# Create list (bir nechta taom)
# -----------------------
def create_list(request):

    # Session cart
    if "cart" not in request.session:
        request.session["cart"] = {}

    cart = request.session["cart"]
    context = {}

    if request.method == "POST":

        camera_image = request.POST.get("camera_image")
        images = request.FILES.getlist("images")
        files_to_process = []

        # Kamera rasm
        if camera_image:
            try:
                format, imgstr = camera_image.split(';base64,')
                ext = format.split('/')[-1]
                file_name = f"{uuid.uuid4()}.{ext}"
                files_to_process.append(ContentFile(base64.b64decode(imgstr), name=file_name))
            except Exception:
                context["error"] = "Kamera rasmni olishda xatolik yuz berdi."
                return render(request, "create_list.html", context)

        # Fayl rasm
        for img in images:
            if not is_valid_image(img):
                continue  # noto'g'ri fayllar e'tiborsiz
            files_to_process.append(img)

        if not files_to_process:
            context["error"] = "Hech qanday rasm yuklanmadi yoki noto‘g‘ri fayl tanlandi!"
            return render(request, "create_list.html", context)

        # Har bir rasmni AI orqali aniqlash
        for image in files_to_process:
            path = os.path.join(settings.MEDIA_ROOT, image.name)
            with open(path, "wb+") as f:
                for chunk in image.chunks():
                    f.write(chunk)

            try:
                detected = detect_food(path)
            except Exception:
                detected = []

            if detected:
                food_name = detected[0].strip().lower()
                food = Food.objects.filter(name=food_name).first()
                if food:
                    cart[food_name] = cart.get(food_name, 0) + 1

            if os.path.exists(path):
                os.remove(path)

        # Session saqlash
        request.session["cart"] = cart
        request.session.modified = True

    # Cart ni tayyorlash
    cart_list = []
    total = 0
    for name, count in cart.items():
        food = Food.objects.filter(name=name).first()
        if food:
            subtotal = count * food.price
            cart_list.append({
                "food": food,
                "count": count,
                "subtotal": subtotal
            })
            total += subtotal

    context["cart"] = cart_list
    context["total"] = total
    context["processed_count"] = sum(item["count"] for item in cart_list)

    # PDF yaratish
    if cart_list:
        pdf_filename = f"chek_{request.session.session_key[-8:] if request.session.session_key else 'temp'}.pdf"
        pdf_path = os.path.join(settings.MEDIA_ROOT, pdf_filename)
        generate_pdf(cart_list, total, pdf_path)
        context["pdf_url"] = f"{settings.MEDIA_URL}{pdf_filename}"

    return render(request, "create_list.html", context)

# -----------------------
# Clear cart
# -----------------------
def clear_cart(request):
    if "cart" in request.session:
        del request.session["cart"]
    return redirect("create_list")

# -----------------------
# Finish list (PDF + session clear)
# -----------------------
def finish_list(request):
    cart = request.session.get("cart", {})
    cart_list = []
    total = 0

    for name, count in cart.items():
        food = Food.objects.filter(name=name).first()
        if food:
            subtotal = count * food.price
            cart_list.append({
                "food": food,
                "count": count,
                "subtotal": subtotal
            })
            total += subtotal

    pdf_filename = "chek.pdf"
    pdf_path = os.path.join(settings.MEDIA_ROOT, pdf_filename)

    if cart_list:
        generate_pdf(cart_list, total, pdf_path)

    if "cart" in request.session:
        del request.session["cart"]

    return render(request, "finish.html", {
        "pdf_url": f"{settings.MEDIA_URL}{pdf_filename}",
        "total": total
    })