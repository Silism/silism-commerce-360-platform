from faker import Faker
import random
from datetime import datetime, timedelta
import uuid
import json
from typing import List, Dict, Any

fake = Faker()

def generate_customers(count: int = 100) -> List[Dict[str, Any]]:
    """Generate sample customers"""
    return [{
        'customer_id': str(uuid.uuid4()),
        'first_name': fake.first_name(),
        'last_name': fake.last_name(),
        'email': fake.unique.email(),
        'phone': fake.phone_number(),
        'address': fake.street_address(),
        'city': fake.city(),
        'country': fake.country(),
        'registration_date': fake.date_time_between(start_date='-2y', end_date='now')
    } for _ in range(count)]

def generate_products(count: int = 50) -> List[Dict[str, Any]]:
    """Generate sample products"""
    categories = ['Electronics', 'Clothing', 'Home', 'Books', 'Toys', 'Sports', 'Beauty']
    return [{
        'product_id': str(uuid.uuid4()),
        'name': f"{fake.word().capitalize()} {fake.word()}",
        'category': random.choice(categories),
        'price': round(random.uniform(5, 500), 2),
        'cost': 0,  # Will be set based on price
        'stock_quantity': random.randint(0, 1000),
        'created_at': fake.date_time_between(start_date='-2y', end_date='-1y')
    } for _ in range(count)]

def generate_orders(customers: List[Dict[str, Any]], products: List[Dict[str, Any]], 
                   count: int = 1000) -> tuple:
    """Generate sample orders and order items"""
    orders = []
    order_items = []
    statuses = ['completed', 'processing', 'shipped', 'delivered', 'cancelled']
    
    # Create a list of customer IDs for faster lookup
    customer_ids = [customer['customer_id'] for customer in customers]
    
    for _ in range(count):
        # Choose a random customer ID from the list
        customer_id = random.choice(customer_ids)
        order_date = fake.date_time_between(start_date='-1y', end_date='now')
        order_id = str(uuid.uuid4())
        
        # Rest of the function remains the same
        num_items = random.randint(1, 5)
        items = random.sample(products, num_items)
        order_total = 0
        
        for i, product in enumerate(items):
            quantity = random.randint(1, 5)
            item_total = quantity * product['price']
            order_total += item_total
            
            order_items.append({
                'order_item_id': str(uuid.uuid4()),
                'order_id': order_id,
                'product_id': product['product_id'],
                'quantity': quantity,
                'unit_price': product['price'],
                'total_price': item_total
            })
        
        # Create order with the selected customer_id
        orders.append({
            'order_id': order_id,
            'customer_id': customer_id,  # This is guaranteed to be valid
            'order_date': order_date,
            'total_amount': round(order_total, 2),
            'status': random.choice(statuses),
            'shipping_address': next(c['address'] for c in customers if c['customer_id'] == customer_id)
        })
    
    return orders, order_items

def generate_payments(orders: List[Dict[str, Any]], count: int = 1000) -> List[Dict[str, Any]]:
    """Generate sample payment data"""
    payments = []
    payment_methods = ['credit_card', 'paypal', 'apple_pay', 'google_pay']
    statuses = ['completed', 'pending', 'failed', 'refunded']
    
    for _ in range(count):
        order = random.choice(orders)
        created_at = order['order_date'] + timedelta(minutes=random.randint(0, 60))
        
        payment = {
            'payment_id': str(uuid.uuid4()),
            'order_id': order['order_id'],
            'amount': order['total_amount'],
            'payment_method': random.choice(payment_methods),
            'status': random.choices(statuses, weights=[0.8, 0.1, 0.05, 0.05])[0],
            'transaction_id': f"txn_{random.randint(1000000000, 9999999999)}",
            'created_at': created_at,
            'updated_at': created_at
        }
        payments.append(payment)
    
    return payments

def generate_web_events(customers: List[Dict[str, Any]], count: int = 5000) -> List[Dict[str, Any]]:
    """Generate sample web events"""
    events = []
    event_types = ['page_view', 'add_to_cart', 'checkout_start', 'payment_info', 'purchase']
    devices = ['desktop', 'mobile', 'tablet']
    browsers = ['chrome', 'safari', 'firefox', 'edge']
    
    for _ in range(count):
        customer = random.choice(customers)
        session_id = str(uuid.uuid4())
        device = random.choice(devices)
        browser = random.choice(browsers)
        timestamp = fake.date_time_between(start_date='-30d', end_date='now')
        
        # Generate a session with multiple events
        for i, event_type in enumerate(event_types):
            if random.random() > 0.8:  # 20% chance to drop off at each step
                break
                
            events.append({
                'event_id': str(uuid.uuid4()),
                'session_id': session_id,
                'customer_id': customer['customer_id'],
                'event_type': event_type,
                'page_url': f"https://example.com/{event_type}",
                'referrer_url': 'https://example.com' if i == 0 else f"https://example.com/{event_types[i-1]}",
                'device_type': device,
                'browser': browser,
                'ip_address': fake.ipv4(),
                'event_timestamp': timestamp + timedelta(seconds=i*10),
                'properties': json.dumps({
                    'user_agent': f"{browser.capitalize()} on {device.capitalize()}",
                    'screen_resolution': f"{random.randint(800, 2000)}x{random.randint(600, 1400)}"
                })
            })
    
    return events

def generate_incidents(count: int = 20) -> List[Dict[str, Any]]:
    """Generate sample incidents"""
    incidents = []
    services = ['checkout', 'search', 'catalog', 'payment', 'auth']
    severities = ['critical', 'high', 'medium', 'low']
    incident_status =['open', 'investigating', 'resolved', 'closed']
    for _ in range(count):
        start_time = fake.date_time_between(start_date='-30d', end_date='now')
        end_time = start_time + timedelta(minutes=random.randint(5, 240))
        
        incident = {
            'incident_id': str(uuid.uuid4()), 
            'title': f"Service disruption in {random.choice(services).capitalize()}",
            'description': fake.paragraph(),
            'service': random.choice(services),
            'severity': random.choices(severities, weights=[0.1, 0.2, 0.3, 0.4])[0],
            'status': random.choice(incident_status),
            'start_time': start_time,
            'end_time': end_time,
            'resolution_time_minutes': int((end_time - start_time).total_seconds() / 60),
            'impact_description': fake.sentence(),
            'created_at': start_time,
            'updated_at': end_time
        }
        incidents.append(incident)
    
    return incidents

def generate_support_tickets(customers: List[Dict[str, Any]], orders: List[Dict[str, Any]], count: int = 200) -> List[Dict[str, Any]]:
    """Generate sample support tickets"""
    tickets = []
    subjects = [
        "Order not received", "Defective product", "Wrong item shipped", 
        "Billing issue", "Return request", "Refund status", "Product question"
    ]
    priorities = ['low', 'medium', 'high', 'urgent']
    ticket_status = ['open', 'investigating', 'resolved', 'closed']

    for _ in range(count):
        customer = random.choice(customers)
        order = random.choice(orders) if random.random() > 0.3 else None
        created_at = fake.date_time_between(start_date='-30d', end_date='now')
        resolved = random.random() > 0.3
        resolved_at = created_at + timedelta(hours=random.randint(1, 72)) if resolved else None
        
        ticket = {
            'ticket_id': str(uuid.uuid4()),
            'customer_id': customer['customer_id'],
            'order_id': order['order_id'] if order else None,
            'subject': random.choice(subjects),
            'description': fake.paragraph(),
            'status': random.choice(ticket_status),
            'priority': random.choices(priorities, weights=[0.4, 0.3, 0.2, 0.1])[0],
            'assigned_to': fake.name(),
            'created_at': created_at,
            'resolved_at': resolved_at,
            'resolution_time_minutes': int((resolved_at - created_at).total_seconds() / 60) if resolved else None
        }
        tickets.append(ticket)
    
    return tickets

def generate_marketing_spend(count: int = 50) -> List[Dict[str, Any]]:
    """Generate sample marketing spend data"""
    campaigns = []
    channels = ['google_ads', 'facebook_ads', 'instagram_ads', 'email', 'affiliate', 'display']
    
    for _ in range(count):
        spend_date = fake.date_between(start_date='-90d', end_date='today')
        campaign = {
            'spend_id': str(uuid.uuid4()),
            'campaign_name': f"{fake.word().capitalize()}_{fake.word()}_{spend_date.strftime('%Y%m')}",
            'channel': random.choice(channels),
            'spend_date': spend_date,
            'amount': round(random.uniform(100, 5000), 2),
            'currency': random.choice(['USD', 'EUR', 'GBP']),
            'impressions': random.randint(1000, 100000),
            'clicks': random.randint(100, 10000),
            'conversions': random.randint(10, 1000),
            'created_at': spend_date
        }
        campaigns.append(campaign)
    
    return campaigns
    
def update_product_costs(products: List[Dict[str, Any]]) -> None:
    """Update product costs based on their prices"""
    for product in products:
        product['cost'] = round(product['price'] * random.uniform(0.3, 0.7), 2)