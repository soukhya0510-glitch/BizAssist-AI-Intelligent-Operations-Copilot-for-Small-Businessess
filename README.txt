BIZASSIST AI - READY-TO-RUN HACKATHON PROJECT

FEATURES
Business owner portal:
1. Business registration and login.
2. Separate dashboard page with business summary.
3. Inventory page: add products, units, prices and stock.
4. Customer enquiry page: enter a message, detect products/quantities, check stock and calculate quotation.
5. Orders page: view orders; approve/reject customer portal requests; approved orders deduct stock.
6. Payments page: record received payments and view balances.
7. Quotation page: print or save an order quotation as PDF.

Customer portal:
1. Separate customer registration and login.
2. Browse products listed by registered businesses.
3. Submit an order request with quantity.
4. View order status in My Orders.

TECHNICAL NOTES
- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask
- Database: SQLite (created automatically as bizassist.db)
- Passwords are stored as hashes.
- The enquiry parser in this prototype is rule-based. Gemini API is not connected in this build.
- Payment tracking is a manual record feature, not a real payment gateway.
- This is a local hackathon/demo prototype. Use a production server, HTTPS, CSRF protection and stronger deployment secrets before public deployment.

EXECUTION STEPS (WINDOWS / VS CODE)
1. Extract BizAssistAI_Separate_Pages.zip.
2. Open the extracted BizAssistAI folder in VS Code (File > Open Folder).
3. Open Terminal > New Terminal.
4. Create a virtual environment (recommended):
   python -m venv venv
5. Activate it:
   Windows PowerShell: .\venv\Scripts\Activate.ps1
   Windows CMD: venv\Scripts\activate
6. Install packages:
   pip install -r requirements.txt
7. Start the application:
   python app.py
8. Open this address in Chrome/Edge:
   http://127.0.0.1:5000
9. Register a business account. Its sample inventory is added automatically.
10. For the customer side, open:
    http://127.0.0.1:5000/customer
    Register a customer account using a different email address.
11. Keep the terminal running while using the website. Stop it with Ctrl+C.

SAMPLE DEMONSTRATION
Business sample:
Business name: Sri Lakshmi Traders
Email: owner@example.com
Password: BizAssist123
(These are demonstration details; create this account through the registration page.)

Customer sample:
Name: Ananya Rao
Email: customer@example.com
Password: Customer123
(Use a different email from the business account.)

Sample products seeded for every new business:
Rice - ₹1,200 per bag - 50 bags
Wheat - ₹900 per bag - 40 bags
Sugar - ₹45 per kg - 100 kg
Cooking Oil - ₹150 per litre - 60 litres
Toor Dal - ₹140 per kg - 35 kg
Coffee Powder - ₹280 per kg - 20 kg

SAMPLE OWNER ENQUIRIES AND EXPECTED OUTPUTS
A. "I need 20 bags of rice and 10 bags of wheat. Please deliver tomorrow."
   Rice: 20 x ₹1,200 = ₹24,000
   Wheat: 10 x ₹900 = ₹9,000
   Total quotation = ₹33,000; delivery = Tomorrow.
   After owner approval: Rice stock 30 bags; Wheat stock 30 bags.

B. "I need 5 bags of wheat, 10 kg of sugar and 5 litres of cooking oil."
   Wheat ₹4,500 + Sugar ₹450 + Oil ₹750 = ₹5,700.

C. "I want 5 bags of rice, 5 bags of wheat, 10 kg of toor dal and 5 kg of coffee powder."
   Rice ₹6,000 + Wheat ₹4,500 + Toor Dal ₹1,400 + Coffee ₹1,400 = ₹13,300.

D. "I need 50 kg of sugar for my shop."
   50 x ₹45 = ₹2,250.

E. "Please provide 10 kg of coffee powder and deliver tomorrow."
   10 x ₹280 = ₹2,800; delivery = Tomorrow.

F. "I need 100 bags of rice."
   Stock warning: only 50 bags are available.

SAMPLE CUSTOMER DEMONSTRATION
1. Register/login as customer at /customer.
2. Browse products. Example: Rice, ₹1,200 per bag, 50 available.
3. Enter quantity 2 and click Place Order Request.
4. Expected request total: ₹2,400; status: Pending.
5. Log out. Sign in as the business owner.
6. Open Order Management. Approve the pending customer order.
7. Rice stock decreases from 50 to 48 and a ₹2,400 pending payment record is created.
8. Sign in again as the customer and open My Orders. Status shows Approved.

SAMPLE PAYMENT OUTPUT
For a ₹2,400 approved order:
- Record ₹1,000 received -> Paid ₹1,000; balance ₹1,400; status Partially Paid.
- Record remaining ₹1,400 -> Paid ₹2,400; balance ₹0; status Paid.

SAMPLE PAGE URLS
Business login: http://127.0.0.1:5000/
Customer login/register: http://127.0.0.1:5000/customer
Business dashboard: http://127.0.0.1:5000/dashboard
Inventory: http://127.0.0.1:5000/inventory
Enquiry assistant: http://127.0.0.1:5000/enquiries
Order management: http://127.0.0.1:5000/orders
Payment tracking: http://127.0.0.1:5000/payments
Customer store: http://127.0.0.1:5000/customer/home (after customer login)
Customer orders: http://127.0.0.1:5000/customer/orders (after customer login)
