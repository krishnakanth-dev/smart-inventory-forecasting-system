# Smart Inventory Forecasting System (SIFS)



An AI/ML-powered inventory management and demand forecasting application designed to help small and medium-sized businesses make smarter inventory decisions.



## Overview



Managing inventory manually can lead to overstocking, stock shortages, unnecessary expenses, and missed sales opportunities.



The Smart Inventory Forecasting System helps business owners manage products, track sales, monitor inventory, and forecast future product demand using machine learning.



The application combines inventory management features with data-driven demand forecasting to support better purchasing and replenishment decisions.



## Key Features



### 1. Dashboard

- View important business and inventory information.

- Monitor sales and inventory performance.

- Identify products that need attention.



### 2. Product Management

- Add, update, and manage products.

- Maintain product prices and supplier information.

- Organize products by category.



### 3. Inventory Management

- Monitor available stock.

- Track inventory levels.

- Identify low-stock products.



### 4. Sales Management

- Record daily sales.

- Import historical sales data.

- Validate sales data completeness before forecasting.



### 5. AI/ML Demand Forecasting

- Train machine learning models using verified historical sales data.

- Forecast product demand for 7, 14, or 30 days.

- Use historical demand patterns and time-based features.

- Support products with limited historical data through similar-product demand information.

- Compare forecasting approaches and evaluate model performance.



### 6. Reorder Recommendations

- Identify products that may need replenishment.

- Calculate suggested reorder quantities.

- Consider demand, lead time, and safety stock.



### 7. Reports

- View business and inventory performance.

- Analyze sales and forecasting information.

- Export reports.



### 8. Authentication and Security

- User registration and login.

- JWT-based authentication.

- Password reset through email.

- Password strength validation.

- Login rate limiting.




## Application Screenshots

The following screenshots demonstrate the actual application interface and its major features.

### 1. Dashboard

![Dashboard](screenshots/dashboard.png)

### 2. Product Management

![Products](screenshots/products.png)

### 3. Inventory Management

![Inventory](screenshots/inventory.png)

### 4. Sales Management

| Sales Overview | Sales Entry |
|---|---|
| ![Sales Summary](screenshots/sales-summary.png) | ![Sales Entry](screenshots/sales-entry.png) |

![Sales History](screenshots/sales-history.png)

### 5. AI/ML Demand Forecasting

![Forecast Overview](screenshots/forecasts-overview.png)

| Forecast Details | Forecast History |
|---|---|
| ![Forecast Details](screenshots/forecasts-details.png) | ![Forecast History](screenshots/forecasts-history.png) |

### 6. Reorder Recommendations

![Reorder](screenshots/reorder.png)

### 7. Business Reports

![Reports](screenshots/reports.png)

## Technology Stack



| Component | Technologies |

|---|---|

| Frontend | React, JavaScript, Vite |

| UI and Charts | CSS, Recharts, Lucide React |

| Backend | Python, Flask |

| Database | MySQL |

| ORM | Flask-SQLAlchemy, SQLAlchemy |

| Machine Learning | Scikit-learn, Pandas, NumPy |

| Data Processing | Pandas, NumPy |

| Authentication | Flask-JWT-Extended |

| Excel Processing | OpenPyXL, SheetJS |

| PDF Reports | jsPDF |



## Machine Learning Approach



The forecasting module uses historical sales information to estimate future product demand.



### Data Preparation

- Uses verified daily sales records.

- Includes confirmed zero-sales days.

- Avoids treating unverified missing sales records as zero demand.

- Checks historical data completeness before model training.



### Feature Engineering



The forecasting pipeline uses features such as:



- Previous-day demand.

- Previous 2, 3, 7, and 14-day demand.

- 7-day and 14-day rolling averages.

- Day of the week.

- Day of the month.

- Month and season.

- Weekend and month-start indicators.



### Machine Learning Models



The project includes:



- Linear Regression

- Random Forest Regressor

- Gradient Boosting Regressor



Forecasting uses historical demand patterns and evaluates model performance before storing predictions.



**Historical data requirement:** The current forecasting readiness workflow requires at least 35 days of verified historical data. The previous day's sales data must also be confirmed complete before forecasting.



## Project Structure

```text
Smart-Inventory-Forecasting/
|
+-- backend/
|   +-- app/
|   |   +-- ml/
|   |   +-- models/
|   |   +-- routes/
|   |   +-- services/
|   +-- requirements.txt
|   +-- run.py
|   +-- .env.example
|
+-- frontend/
|   +-- public/
|   +-- src/
|   |   +-- assets/
|   |   +-- components/
|   |   +-- context/
|   |   +-- pages/
|   |   +-- services/
|   +-- package.json
|   +-- .env.example
|
+-- database_schema.sql
+-- README.md
```

## Installation and Setup



### Prerequisites



Install the following:



- Python 3.13 or compatible Python version.

- Node.js and npm.

- MySQL 8.0 or compatible MySQL version.

- Git.



### 1. Clone the Repository



```bash

git clone https://github.com/krishnakanth-dev/smart-inventory-forecasting-system.git

cd Smart-Inventory-Forecasting

```






### 2. Set Up the MySQL Database



Create a new, empty MySQL database:



```sql

CREATE DATABASE smart_inventory_db;

```



Import `database_schema.sql` into this newly created database.



**Important:** The supplied SQL schema contains `DROP TABLE IF EXISTS` statements. Import it only into a fresh, empty database. Do not import it into an existing database containing important information.



### 3. Set Up the Backend



Open a terminal in the project root:



```powershell

cd backend

```



Create a virtual environment:



```powershell

python -m venv venv

```



Activate it:



```powershell

.\\venv\\Scripts\\Activate.ps1

```



Install dependencies:



```powershell

python -m pip install -r requirements.txt

```



Create your environment configuration:



```powershell

Copy-Item .env.example .env

```



Open `backend/.env` and configure your own values:



- `SECRET_KEY`

- `JWT_SECRET_KEY`

- `DB_HOST`

- `DB_PORT`

- `DB_USER`

- `DB_PASSWORD`

- `DB_NAME`

- `DB_TEST_NAME`

- `MAIL_USERNAME`

- `MAIL_PASSWORD`

- `FRONTEND_URL`



For a fresh local installation, use:



```env

DB_NAME=smart_inventory_db

SIFS_USE_TEST_DB=false

```



Generate your own secret keys and configure your own Gmail application password if you want email-based password reset functionality.



Never upload your actual `.env` file.



Start the backend:



```powershell

python run.py

```



The Flask backend runs at:



`http://127.0.0.1:5000`



### 4. Set Up the Frontend



Open another terminal:



```powershell

cd frontend

```



Install dependencies:



```powershell

npm install

```



Create the frontend environment configuration:



```powershell

Copy-Item .env.example .env

```



The default API configuration is:



```env

VITE_API_BASE_URL=http://127.0.0.1:5000/api

```



Start the frontend:



```powershell

npm run dev

```



The frontend runs at:



`http://localhost:5173`



## Running the Application



Start both servers:



| Application | Command | Address |

|---|---|---|

| Backend | `python run.py` | http://127.0.0.1:5000 |

| Frontend | `npm run dev` | http://localhost:5173 |



Open the frontend address in your browser to access the application.

## Deployment

The application is deployed using the following cloud services:

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend API | Render |
| Production Database | TiDB Cloud |

The frontend communicates with the deployed Flask backend through the configured production API URL.

### Production Environment Configuration

- Configure `VITE_API_BASE_URL` in the frontend deployment environment.
- Configure database connection settings and application secrets in the backend environment.
- Keep production credentials and secret keys out of source control.
- Use a separate database for testing and production.

### Production Testing

The deployed application was tested using a separate production test account.

The following operations were verified:

- User registration and login.
- Product creation.
- Inventory creation and stock tracking.
- Sales recording and automatic inventory deduction.
- Dashboard metrics and inventory health.
- Reorder recommendation handling when forecast data is insufficient.
- Business reports and sales history.
- Excel and PDF report exports.

Forecast generation requires at least 35 consecutive verified sales days. It was not fully validated using the newly created production test account because sufficient verified history was unavailable.

## Testing



The backend includes test scripts covering:



- Forecasting pipeline.

- Historical data verification.

- Sales completeness validation.

- Forecast storage safety.

- Machine learning features.

- Reorder recommendations.

- Forecast API validation.



The scripts are located in the `backend/` directory.



Run individual tests from the backend directory using Python, for example:



```powershell

python test_verified_data.py

```



Some test scripts require a correctly configured test database. Review their database configuration before execution.



## Security Notes



- Never commit `.env` files or real credentials.

- Use separate databases for testing and normal application use.

- Generate unique secret keys for your installation.

- Do not expose development server debug mode in production.

- Use HTTPS and production-appropriate server configuration when deploying.



## Future Improvements



- Enhanced cloud deployment monitoring and optimization.

- Advanced forecasting model optimization.

- More comprehensive business analytics.

- Automated inventory notifications.

- Additional supplier management capabilities.



## Author



**Kavali Krishna Kanth**



GitHub: https://github.com/krishnakanth-dev



LinkedIn: https://linkedin.com/in/k-krishna-kanth-248b6835a



## License



Choose and add an appropriate open-source license before allowing others to reuse or distribute this project.
