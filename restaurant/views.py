from django.shortcuts import render, get_object_or_404
from django.core import serializers as django_serializers
from datetime import datetime
import json

from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse, JsonResponse

from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.decorators import api_view, permission_classes

from django.contrib.auth.models import User, Group

from .forms import BookingForm
from .models import Menu, Booking, Category, Cart, Order, OrderItem
from .serializers import (
    CategorySerializer, MenuSerializer, UserSerializer,
    CartSerializer, OrderSerializer
)
from .permissions import IsManager, IsDeliveryCrew


# ─── Web pages (Django templates) ───────────────────────────────────────────

def home(request):
    return render(request, 'index.html')


def about(request):
    return render(request, 'about.html')


def reservations(request):
    date = request.GET.get('date', datetime.today().date())
    bookings_qs = Booking.objects.all()
    booking_json = django_serializers.serialize('json', bookings_qs)
    return render(request, 'bookings.html', {"bookings": booking_json})


def book(request):
    form = BookingForm()
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            form.save()
    context = {'form': form}
    return render(request, 'book.html', context)


def menu(request):
    menu_data = Menu.objects.all()
    main_data = {"menu": menu_data}
    return render(request, 'menu.html', {"menu": main_data})


def display_menu_item(request, pk=None):
    if pk:
        menu_item = Menu.objects.get(pk=pk)
    else:
        menu_item = ""
    return render(request, 'menu_item.html', {"menu_item": menu_item})


# ─── Booking JSON endpoint (used by book.html JS) ───────────────────────────
# Note: csrf_exempt is required here because this endpoint is called via raw
# fetch() from book.html without a CSRF token attached. In a production
# deployment this should instead send the token via header, but is left as
# csrf_exempt to match the front-end JS provided in the course starter code.

@csrf_exempt
def bookings(request):
    if request.method == 'GET':
        date = request.GET.get('date', datetime.today().date())
        bookings_qs = Booking.objects.all().filter(reservation_date=date)
        booking_json = django_serializers.serialize('json', bookings_qs)
        return HttpResponse(booking_json, content_type='application/json')

    elif request.method == 'POST':
        data = json.load(request)
        booking = Booking(
            first_name=data['first_name'],
            reservation_date=data['reservation_date'],
            reservation_slot=data['reservation_slot'],
        )
        booking.save()
        return JsonResponse({'status': 'success'})


# ─── REST API: Categories ────────────────────────────────────────────────────

class CategoryListView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]


# ─── REST API: Menu Items ─────────────────────────────────────────────────────

class MenuItemListView(generics.ListCreateAPIView):
    queryset = Menu.objects.all()
    serializer_class = MenuSerializer
    ordering_fields = ['price', 'name']

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Menu.objects.all()
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category__title__icontains=category)
        ordering = self.request.query_params.get('ordering')
        if ordering in ['price', '-price', 'name', '-name']:
            queryset = queryset.order_by(ordering)
        return queryset


class MenuItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Menu.objects.all()
    serializer_class = MenuSerializer

    def get_permissions(self):
        if self.request.method in ['PUT', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def patch(self, request, *args, **kwargs):
        if request.user.groups.filter(name='Manager').exists() or request.user.is_staff:
            return super().partial_update(request, *args, **kwargs)
        return Response({'message': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)


# ─── REST API: Manager group management ──────────────────────────────────────

class ManagerListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        managers = User.objects.filter(groups__name='Manager')
        return Response(UserSerializer(managers, many=True).data)

    def post(self, request):
        username = request.data.get('username')
        user = get_object_or_404(User, username=username)
        manager_group, _ = Group.objects.get_or_create(name='Manager')
        manager_group.user_set.add(user)
        return Response({'message': f'{username} added to Manager group'}, status=status.HTTP_201_CREATED)


class ManagerDetailView(APIView):
    permission_classes = [IsAdminUser]

    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        manager_group = get_object_or_404(Group, name='Manager')
        manager_group.user_set.remove(user)
        return Response({'message': f'{user.username} removed from Manager group'})


# ─── REST API: Delivery crew group management ────────────────────────────────

class DeliveryCrewListView(APIView):
    permission_classes = [IsManager | IsAdminUser]

    def get(self, request):
        crew = User.objects.filter(groups__name='Delivery crew')
        return Response(UserSerializer(crew, many=True).data)

    def post(self, request):
        username = request.data.get('username')
        user = get_object_or_404(User, username=username)
        crew_group, _ = Group.objects.get_or_create(name='Delivery crew')
        crew_group.user_set.add(user)
        return Response({'message': f'{username} added to Delivery crew'}, status=status.HTTP_201_CREATED)


class DeliveryCrewDetailView(APIView):
    permission_classes = [IsManager | IsAdminUser]

    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        crew_group = get_object_or_404(Group, name='Delivery crew')
        crew_group.user_set.remove(user)
        return Response({'message': f'{user.username} removed from Delivery crew'})


# ─── REST API: Cart ────────────────────────────────────────────────────────────

class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart_items = Cart.objects.filter(user=request.user)
        return Response(CartSerializer(cart_items, many=True).data)

    def post(self, request):
        serializer = CartSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request):
        Cart.objects.filter(user=request.user).delete()
        return Response({'message': 'Cart cleared'})


# ─── REST API: Orders ────────────────────────────────────────────────────────

class OrderListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.groups.filter(name='Manager').exists() or user.is_staff:
            orders = Order.objects.all()
        elif user.groups.filter(name='Delivery crew').exists():
            orders = Order.objects.filter(delivery_crew=user)
        else:
            orders = Order.objects.filter(user=user)
        return Response(OrderSerializer(orders, many=True).data)

    def post(self, request):
        cart_items = Cart.objects.filter(user=request.user)
        if not cart_items.exists():
            return Response({'message': 'Cart is empty'}, status=status.HTTP_400_BAD_REQUEST)

        total = sum(item.price for item in cart_items)
        order = Order.objects.create(user=request.user, total=total)

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                menuitem=item.menuitem,
                quantity=item.quantity,
                unit_price=item.unit_price,
                price=item.price,
            )
        cart_items.delete()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        if not (request.user == order.user or
                request.user.groups.filter(name='Manager').exists() or
                request.user.is_staff or
                request.user == order.delivery_crew):
            return Response({'message': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        return Response(OrderSerializer(order).data)

    def patch(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        user = request.user

        if user.groups.filter(name='Manager').exists() or user.is_staff:
            delivery_crew_id = request.data.get('delivery_crew')
            if delivery_crew_id:
                order.delivery_crew = get_object_or_404(User, pk=delivery_crew_id)
            order.status = request.data.get('status', order.status)
            order.save()
            return Response(OrderSerializer(order).data)

        if user.groups.filter(name='Delivery crew').exists() and order.delivery_crew == user:
            order.status = request.data.get('status', order.status)
            order.save()
            return Response(OrderSerializer(order).data)

        return Response({'message': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)

    def delete(self, request, pk):
        if not (request.user.groups.filter(name='Manager').exists() or request.user.is_staff):
            return Response({'message': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        order = get_object_or_404(Order, pk=pk)
        order.delete()
        return Response({'message': 'Order deleted'})
