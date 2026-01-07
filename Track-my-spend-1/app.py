from flask import Flask, render_template, request, redirect, url_for, session, flash
import json
import os
import hashlib
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'supersecretkeychangeinproduction'

DATA_DIR = 'data'
USERS_FILE = os.path.join(DATA_DIR, 'users.json')

if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

def load_users():
    if not os.path.exists(USERS_FILE):
        return []
    with open(USERS_FILE, 'r') as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)

def get_user(email):
    users = load_users()
    email = email.lower()
    for user in users:
        if user['email'] == email:
            return user
    return None

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'email' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def load_user_data(email):
    data_file = os.path.join(DATA_DIR, f'{email}_data.json')
    if not os.path.exists(data_file):
        return {
            'transactions': [], 
            'budgets': [], 
            'balance': 0,
            'income_categories': ['Salary', 'Freelance', 'Investment', 'Business', 'Gift', 'Others'],
            'expense_categories': ['Groceries', 'Entertainment', 'Utilities', 'Transport', 'Health', 'Education', 'Others']
        }
    with open(data_file, 'r') as f:
        data = json.load(f)
        if 'balance' not in data:
            data['balance'] = 0
        if 'income_categories' not in data:
            data['income_categories'] = ['Salary', 'Freelance', 'Investment', 'Business', 'Gift', 'Others']
        if 'expense_categories' not in data:
            data['expense_categories'] = ['Groceries', 'Entertainment', 'Utilities', 'Transport', 'Health', 'Education', 'Others']
        return data

def save_user_data(email, data):
    data_file = os.path.join(DATA_DIR, f'{email}_data.json')
    with open(data_file, 'w') as f:
        json.dump(data, f, indent=2)

def format_inr(amount):
    return "₹{:,.2f}".format(amount)

@app.context_processor
def utility_processor():
    return dict(format_inr=format_inr, datetime=datetime)

@app.route('/')
def index():
    if 'email' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'email' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if not (name and email and password and confirm):
            flash('Please fill all fields.', 'error')
            return render_template('register.html')
        if password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')
        if get_user(email):
            flash('User with this email already exists.', 'error')
            return render_template('register.html')
        users = load_users()
        users.append({
            'name': name,
            'email': email,
            'password': hash_password(password)
        })
        save_users(users)
        save_user_data(email, {
            'transactions': [], 
            'budgets': [], 
            'balance': 0,
            'income_categories': ['Salary', 'Freelance', 'Investment', 'Business', 'Gift', 'Others'],
            'expense_categories': ['Groceries', 'Entertainment', 'Utilities', 'Transport', 'Health', 'Education', 'Others']
        })
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'email' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = get_user(email)
        if not user:
            flash('User not found.', 'error')
            return render_template('login.html')
        if hash_password(password) != user['password']:
            flash('Incorrect password.', 'error')
            return render_template('login.html')
        session['email'] = user['email']
        session['name'] = user['name']
        flash('Login successful!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    email = session['email']
    data = load_user_data(email)

    if request.method == 'POST':
        if 'add_transaction' in request.form:
            try:
                amount = float(request.form.get('amount', 0))
                category = request.form.get('category', '')
                transaction_type = request.form.get('transaction_type', '')
                payment_method = request.form.get('payment_method', '')
                date_str = request.form.get('date', '')
                description = request.form.get('description', '').strip()
                split_with = request.form.get('split_with', '').strip()

                if amount <= 0:
                    flash('Amount must be a positive number.', 'error')
                    return redirect(url_for('dashboard'))
                if not category:
                    flash('Please choose a category.', 'error')
                    return redirect(url_for('dashboard'))
                if not transaction_type:
                    flash('Please choose transaction type.', 'error')
                    return redirect(url_for('dashboard'))
                if not payment_method:
                    flash('Please choose payment method.', 'error')
                    return redirect(url_for('dashboard'))
                if not date_str:
                    flash('Please provide a valid date.', 'error')
                    return redirect(url_for('dashboard'))

                datetime.strptime(date_str, '%Y-%m-%d')

                transaction = {
                    'amount': amount,
                    'category': category,
                    'type': transaction_type,
                    'payment_method': payment_method,
                    'date': date_str,
                    'description': description if description else None,
                    'split_with': split_with if split_with else None,
                }

                # Update balance based on transaction type
                if transaction_type == 'income':
                    data['balance'] += amount
                else:  # expense
                    data['balance'] -= amount

                data['transactions'].insert(0, transaction)
                save_user_data(email, data)
                flash('Transaction added!', 'success')
                return redirect(url_for('dashboard'))
            except Exception as e:
                flash('Error adding transaction: ' + str(e), 'error')
                return redirect(url_for('dashboard'))

        elif 'add_category' in request.form:
            try:
                category_name = request.form.get('category_name', '').strip()
                category_type = request.form.get('category_type', '')
                
                if not category_name:
                    flash('Please enter a category name.', 'error')
                    return redirect(url_for('dashboard'))
                if not category_type:
                    flash('Please choose category type.', 'error')
                    return redirect(url_for('dashboard'))
                
                if category_type == 'income':
                    if category_name not in data['income_categories']:
                        data['income_categories'].append(category_name)
                        flash('Income category added!', 'success')
                    else:
                        flash('Category already exists.', 'error')
                else:
                    if category_name not in data['expense_categories']:
                        data['expense_categories'].append(category_name)
                        flash('Expense category added!', 'success')
                    else:
                        flash('Category already exists.', 'error')
                
                save_user_data(email, data)
                return redirect(url_for('dashboard'))
            except Exception as e:
                flash('Error adding category: ' + str(e), 'error')
                return redirect(url_for('dashboard'))

        elif 'add_budget' in request.form:
            try:
                category = request.form.get('budget_category', '')
                limit_amount = float(request.form.get('limit_amount', 0))
                if not category:
                    flash('Please choose a category.', 'error')
                    return redirect(url_for('dashboard'))
                if limit_amount <= 0:
                    flash('Limit amount must be a positive number.', 'error')
                    return redirect(url_for('dashboard'))
                index = next((i for i,b in enumerate(data['budgets']) if b['category'] == category), -1)
                if index >= 0:
                    data['budgets'][index]['limit_amount'] = limit_amount
                else:
                    data['budgets'].append({'category': category, 'limit_amount': limit_amount})
                save_user_data(email, data)
                flash('Budget set/updated!', 'success')
                return redirect(url_for('dashboard'))
            except Exception as e:
                flash('Error setting budget: ' + str(e), 'error')
                return redirect(url_for('dashboard'))

    expenses_by_category = {}
    total_income = 0
    total_expenses = 0
    
    for t in data['transactions']:
        if t.get('type', 'expense') == 'expense':
            expenses_by_category[t['category']] = expenses_by_category.get(t['category'], 0) + t['amount']
            total_expenses += t['amount']
        else:
            total_income += t['amount']

    # Prepare chart data
    from collections import defaultdict
    daily_expenses = defaultdict(float)
    weekly_expenses = defaultdict(float)
    monthly_expenses = defaultdict(float)
    yearly_expenses = defaultdict(float)
    
    for t in data['transactions']:
        if t.get('type', 'expense') == 'expense':
            date_obj = datetime.strptime(t['date'], '%Y-%m-%d')
            daily_expenses[t['date']] += t['amount']
            week_start = date_obj.strftime('%Y-W%U')
            weekly_expenses[week_start] += t['amount']
            month_year = date_obj.strftime('%Y-%m')
            monthly_expenses[month_year] += t['amount']
            year = date_obj.strftime('%Y')
            yearly_expenses[year] += t['amount']

    return render_template('dashboard.html', 
                         name=session['name'], 
                         transactions=data['transactions'], 
                         budgets=data['budgets'], 
                         expenses_by_category=expenses_by_category,
                         balance=data.get('balance', 0),
                         total_income=total_income,
                         total_expenses=total_expenses,
                         income_categories=data.get('income_categories', []),
                         expense_categories=data.get('expense_categories', []),
                         daily_expenses=dict(daily_expenses),
                         weekly_expenses=dict(weekly_expenses),
                         monthly_expenses=dict(monthly_expenses),
                         yearly_expenses=dict(yearly_expenses))

@app.route('/delete_transaction/<int:index>', methods=['POST'])
@login_required
def delete_transaction(index):
    email = session['email']
    data = load_user_data(email)
    if 0 <= index < len(data['transactions']):
        transaction = data['transactions'][index]
        # Reverse the balance change
        if transaction.get('type', 'expense') == 'income':
            data['balance'] -= transaction['amount']
        else:
            data['balance'] += transaction['amount']
        
        data['transactions'].pop(index)
        save_user_data(email, data)
        flash('Transaction deleted.', 'success')
    else:
        flash('Invalid transaction index.', 'error')
    return redirect(url_for('dashboard'))

@app.route('/delete_budget/<category>', methods=['POST'])
@login_required
def delete_budget(category):
    email = session['email']
    data = load_user_data(email)
    initial_len = len(data['budgets'])
    data['budgets'] = [b for b in data['budgets'] if b['category'] != category]
    if len(data['budgets']) < initial_len:
        save_user_data(email, data)
        flash('Budget deleted.', 'success')
    else:
        flash('Budget category not found.', 'error')
    return redirect(url_for('dashboard'))

@app.route('/delete_category/<category_type>/<category_name>', methods=['POST'])
@login_required
def delete_category(category_type, category_name):
    email = session['email']
    data = load_user_data(email)
    
    if category_type == 'income':
        if category_name in data['income_categories']:
            data['income_categories'].remove(category_name)
            save_user_data(email, data)
            flash('Income category deleted.', 'success')
        else:
            flash('Category not found.', 'error')
    else:
        if category_name in data['expense_categories']:
            data['expense_categories'].remove(category_name)
            save_user_data(email, data)
            flash('Expense category deleted.', 'success')
        else:
            flash('Category not found.', 'error')
    
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
