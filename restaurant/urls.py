from django.urls import path
from . import views

urlpatterns = [
    # Web pages
    path('', views.home, name="home"),
    path('about/', views.about, name="about"),
    path('book/', views.book, name="book"),
    path('reservations/', views.reservations, name="reservations"),
    path('menu/', views.menu, name="menu"),
    path('menu_item/<int:pk>/', views.display_menu_item, name="menu_item"),
    path('bookings/', views.bookings, name='bookings'),

    # REST API
    path('api/categories', views.CategoryListView.as_view()),
    path('api/menu-items', views.MenuItemListView.as_view()),
    path('api/menu-items/<int:pk>', views.MenuItemDetailView.as_view()),

    path('api/groups/manager/users', views.ManagerListView.as_view()),
    path('api/groups/manager/users/<int:pk>', views.ManagerDetailView.as_view()),
    path('api/groups/delivery-crew/users', views.DeliveryCrewListView.as_view()),
    path('api/groups/delivery-crew/users/<int:pk>', views.DeliveryCrewDetailView.as_view()),

    path('api/cart/menu-items', views.CartView.as_view()),

    path('api/orders', views.OrderListView.as_view()),
    path('api/orders/<int:pk>', views.OrderDetailView.as_view()),
]
