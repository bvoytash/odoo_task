# Sale Blanket Auto Split (Odoo)

This repository contains a custom Odoo addon (`sale_blanket_autosplit`) and a simple Docker setup (Odoo 17 + PostgreSQL) to run it locally.  
The module automatically applies blanket contracts to sale orders: it splits quantities, applies contract prices, and handles leftover quantities using the customer’s pricelist.

---

## 1. Clone the repository

```bash
git clone https://github.com/bvoytash/odoo_task.git
cd odoo_task
```

## 2. Environment variables
### Create your .env file:
```bash
cp .env.example .env
```

```
POSTGRES_DB=postgres
POSTGRES_USER=odoo
POSTGRES_PASSWORD=odoo

ODOO_DB_HOST=db
ODOO_DB_USER=${POSTGRES_USER}
ODOO_DB_PASSWORD=${POSTGRES_PASSWORD}

ODOO_MASTER_PASSWORD=admin
```

## 3. Start Odoo with Docker
```bash
docker compose up
```

### Open 
```
http://localhost:8069
```

On first run:
	1.	Enter master password (admin)
	2.	Create database (e.g. odoo)


## 4. Install the module
	1.	Go to Apps
	2.	Enable Developer Mode
	3.	Debug menu → Update Apps List
	4.	Clear “Apps” filter
	5.	Search for:
  ```
  Sale Blanket Auto Split
  ```
  6.	Install it

## 5. What the module does

New models
	•	sale.blanket.contract
Customer, start/end dates, active flag, status, contract lines.
	•	sale.blanket.contract.line
Product, contract quantity, contract price, available quantity computation.

Extensions
	•	sale.order.line → new field blanket_contract_line_id
	•	sale.order → overrides create() and write() to apply auto-splitting

Logic overview

When saving a sale order in draft/sent:
	1.	Loads valid blanket contracts for the customer
	2.	Matches products to contract lines
	3.	Allocates quantities across contracts
	4.	Creates:
	•	Contract-split lines with contract prices
	•	One leftover line with pricelist price (if applicable)

