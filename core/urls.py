
from django.urls import path, include
from .import views
urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("logout/", views.logout_view, name="logout"),
    path("product/add/",views.product_add_view,name="product_add"),
    path('category/', views.category_view, name='category'),
    path('customer/', views.customer_view, name='customer'),
    path('sales/', views.sales_view, name='sales'),
    path('pay-due/<int:sale_id>/', views.pay_due_view, name='pay_due'),
    path('sales-report/', views.sales_report_view, name='sales_report'),
    path('profit-loss/', views.profit_loss_view, name='profit_loss'),]
