from django.shortcuts import render, redirect
from django.db.models import Sum, Count,Q
from django.utils import timezone
from .models import Product, Customer, Sale
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import IntegrityError
from .models import Product, Customer, Sale, SaleItem, Category, Business
from decimal import Decimal
def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        
        user = authenticate(
            request,
            username=username,
            password=password
        )
        
        if user is not None:
            login(request, user)
            return redirect("dashboard")
        else:
            messages.error(request, "Invalid username or password")
            
    return render(request, "login.html")

#2.Registration
def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        if not username or not password:
            messages.error(request, "All fields are required")
            
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, "Username already exists")
            
        else:
            try:
                User.objects.create_user(
                    username=username,
                    password=password
                )
                messages.success(request, "Registration successful")
                return redirect("login")
                
            except IntegrityError:
                messages.error(request, "Username already exists")

    return render(request, "register.html")

#3.Logout View
def logout_view(request):
    logout(request)
    return redirect("login")

# 4. Professional Dashboard View
@login_required(login_url="login")
def dashboard_view(request):
    today = timezone.now().date()
    
    total_products = Product.objects.count()
    total_customers = Customer.objects.count()
    total_sales_count = Sale.objects.count()

    # Calculate total sales, total cash revenue, and total due amount
    sales_data = Sale.objects.aggregate(
        total_sales_amount=Sum('total_amount'),
        total_revenue=Sum('paid_amount'),
        total_due=Sum('due_amount')
    )
    
    total_sales_amount = sales_data['total_sales_amount'] or 0
    total_revenue = sales_data['total_revenue'] or 0
    total_due = sales_data['total_due'] or 0

    # Today's total sales
    today_sales = Sale.objects.filter(date__date=today).aggregate(
        total=Sum('total_amount')
    )['total'] or 0

    # Low stock products (5 or fewer items left)
    low_stock_products = Product.objects.filter(stock__lte=5).order_by('stock')

    # Latest 5 sales
    recent_sales = Sale.objects.select_related('customer').all().order_by('-date')[:5]

    context = {
        "total_products": total_products,
        "total_customers": total_customers,
        "total_sales_count": total_sales_count,
        "total_sales_amount": total_sales_amount,
        "total_revenue": total_revenue,
        "total_due": total_due,
        "today_sales": today_sales,
        "low_stock_products": low_stock_products,
        "recent_sales": recent_sales,
    }

    return render(request, "dashboard.html", context)

#5.Product Add View
@login_required(login_url="login")
def product_add_view(request):
    if request.method == "POST":
        name = request.POST.get('name')
        sku = request.POST.get('sku')
        price = request.POST.get('price')
        stock = request.POST.get('stock')
        description = request.POST.get('description')

        Product.objects.create(
            name=name,
            sku=sku,
            price=price,
            stock=stock,
            description=description
        )
        return redirect('dashboard')
        
    return render(request, 'product_add.html') 
    #6. Category View
@login_required(login_url="login")
def category_view(request):
    business = Business.objects.first()
    if not business:
        business=Business.objects.create(name="My Shop",owner=request.user)
    if request.method == "POST":
        name = request.POST.get('name')
        if name and business:
            Category.objects.create(business=business, name=name)
        return redirect('category')
    
    categories = Category.objects.all()
    return render(request, 'category.html', {'categories': categories})
    #7.Customer View
@login_required(login_url="login")
def customer_view(request):
    business = Business.objects.first()
    if request.method == "POST":
        name = request.POST.get('name')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        if name and business:
            Customer.objects.create(business=business, name=name, phone=phone, address=address)
        return redirect('customer')
    
    search_query = request.GET.get('q', '').strip()
    if search_query:
        customers = Customer.objects.filter(
            Q(name__icontains=search_query) | Q(phone__icontains=search_query)
        )
    else:
        customers = Customer.objects.all()

    return render(request, 'customer.html', {
        'customers': customers,
        'search_query': search_query
    })

#8. Sales & Billing View (with Automatic Stock Update, Payment Management, Search & Filter)
@login_required(login_url="login")
def sales_view(request):
    business = Business.objects.first()
    products = Product.objects.all()
    customers = Customer.objects.all()

    if request.method == "POST":
        customer_id = request.POST.get('customer')
        product_id = request.POST.get('product')
        quantity = int(request.POST.get('quantity'))

        paid_input = request.POST.get('paid_amount')
        paid_amount = Decimal(paid_input) if paid_input else Decimal('0')

        product = Product.objects.get(id=product_id)
        customer = Customer.objects.get(id=customer_id) if customer_id else None

        if product.stock >= quantity:
            total = product.price * quantity
            
            sale = Sale.objects.create(
                business=business,
                customer=customer,
                total_amount=total,
                paid_amount=paid_amount
            )
            SaleItem.objects.create(
                sale=sale,
                product=product,
                quantity=quantity,
                price=product.price
            )
            # Automatic Stock Update
            product.stock -= quantity
            product.save()

            messages.success(request, f"Sale completed! Paid: {paid_amount}, Due: {sale.due_amount}")
        else:
            messages.error(request, f"Not enough stock! Available: {product.stock}")

        return redirect('sales')

    sales = Sale.objects.select_related('customer').all().order_by('-date')
    
    search_query = request.GET.get('q', '').strip()
    payment_status = request.GET.get('status', '')

    if search_query:
        sales = sales.filter(customer__name__icontains=search_query)
    
    if payment_status == 'paid':
        sales = sales.filter(due_amount=0)
    elif payment_status == 'due':
        sales = sales.filter(due_amount__gt=0)

    return render(request, 'sales.html', {
        'products': products,
        'customers': customers,
        'sales': sales,
        'search_query': search_query,
        'payment_status': payment_status
    })

# 9. Pay Due Amount View
@login_required(login_url="login")
def pay_due_view(request, sale_id):
    if request.method == "POST":
        sale = Sale.objects.get(id=sale_id)
        amount_input = request.POST.get('due_pay_amount')
        
        if amount_input:
            pay_amount = Decimal(amount_input)
            if pay_amount > 0 and pay_amount <= sale.due_amount:
                sale.paid_amount += pay_amount
                sale.save()  # Automatically recalculates and updates due_amount
                messages.success(request, f"Received {pay_amount} Tk for Invoice #{sale.id}. Remaining due: {sale.due_amount} Tk.")
            else:
                messages.error(request, "Please enter a valid amount (must be greater than 0 and not exceed the due amount).")
                
    return redirect('sales')

# 10. Sales Report View
@login_required(login_url="login")
def sales_report_view(request):
    sales = Sale.objects.select_related('customer').all().order_by('-date')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if start_date and end_date:
        sales = sales.filter(date__date__range=[start_date, end_date])

    totals = sales.aggregate(
        total_amount=Sum('total_amount'),
        total_paid=Sum('paid_amount'),
        total_due=Sum('due_amount')
    )

    context = {
        'sales': sales,
        'start_date': start_date,
        'end_date': end_date,
        'total_amount': totals['total_amount'] or 0,
        'total_paid': totals['total_paid'] or 0,
        'total_due': totals['total_due'] or 0,
    }
    return render(request, 'sales_report.html', context)
    # 11. Profit & Loss Report View
@login_required(login_url="login")
def profit_loss_view(request):
    sale_items = SaleItem.objects.select_related('product', 'sale').all().order_by('-sale__date')
    
    total_revenue = Decimal('0')
    total_cost = Decimal('0')
    report_items = []

    for item in sale_items:
        item_revenue = item.price * item.quantity
        item_cost = item.product.cost_price * item.quantity
        item_profit = item_revenue - item_cost

        total_revenue += item_revenue
        total_cost += item_cost

        report_items.append({
            'sale_id': item.sale.id,
            'date': item.sale.date,
            'product_name': item.product.name,
            'quantity': item.quantity,
            'cost_price': item.product.cost_price,
            'sell_price': item.price,
            'profit': item_profit,
        })

    net_profit = total_revenue - total_cost

    context = {
        'report_items': report_items,
        'total_revenue': total_revenue,
        'total_cost': total_cost,
        'net_profit': net_profit,
    }
    return render(request, 'profit_loss.html', context)
