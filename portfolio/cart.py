"""Panier conservé en session : {identifiant d'ouvrage: quantité}."""
from .models import Book

MAX_QUANTITY = 50


def cart_count(request):
    return sum(request.session.get("cart", {}).values()) if hasattr(request, "session") else 0


def set_quantity(request, book, quantity):
    cart = request.session.get("cart", {})
    if quantity > 0:
        cart[str(book.pk)] = min(quantity, MAX_QUANTITY)
    else:
        cart.pop(str(book.pk), None)
    request.session["cart"] = cart


def cart_lines(request):
    """Lignes encore vendables, au prix actuel de la base de données."""
    cart = request.session.get("cart", {})
    books = Book.objects.live().filter(pk__in=cart.keys())
    lines = [{"book": b, "quantity": cart[str(b.pk)], "subtotal": b.price * cart[str(b.pk)]}
             for b in books if b.buyable]
    return lines, sum(line["subtotal"] for line in lines)
