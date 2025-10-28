cursor.directory
Rules
Trending
Jobs
MCPs
Generate
Members
More
Sign In
TypeScript
23
Python
16
Next.js
12
React
12
PHP
8
JavaScript
6
TailwindCSS
5
Laravel
5
C#
4
Web Development
4
Game Development
4
Expo
4
React Native
4
Flutter
4
Tailwind
4
Testing
4
Vite
4
Supabase
4
Rust
3
API
3
Meta-Prompt
3
Node.js
3
SvelteKit
3
SwiftUI
3
Swift
3
WordPress
3
Angular
2
Blockchain
2
html
2
Backend Development
2
Unity
2
Django
2
FastAPI
2
Microservices
2
Clean Architecture
2
GraphQL
2
Alpine.js
2
Go
2
Golang
2
Best Practices
2
CSS
2
Accessibility
2
ionic
2
cordova
2
angular
2
Java
2
Vue.js
2
Zod
2
Zustand
2
NestJs
2
Node
2
NuxtJS
2
Vue
2
Function
2
Ruby
2
Rails
2
Svelte
2
Terraform
2
UX
2
Vivado
2
FPGA
2
AL
1
Business Central
1
android
1
kotlin
1
Astro
1
Arduino-Framework
1
AutoHotkey
1
Blazor
1
ASP.NET Core
1
Cosmos
1
CosmWasm
1
IBC
1
bootstrap
1
Chrome Extension
1
Browser API
1
Convex
1
cpp
1
c++
1
Data Analyst
1
Jupyter
1
Deep Learning
1
PyTorch
1
Transformer
1
LLM
1
Diffusion
1
devops
1
kubernetes
1
azure
1
python
1
bash
1
ansible
1
REST API
1
.NET
1
Drupal
1
CMS
1
Elixir
1
Phoenix
1
elixir
1
phoenix
1
ex
1
Serverless
1
Fastify
1
typescript
1
Flask
1
Feature-first
1
Bloc
1
Gatsby
1
Ghost
1
Global
1
net/http
1
Observability
1
Security
1
HTML
1
Responsive Design
1
htmx
1
firebase
1
firestore
1
Spring
1
Spring-Boot
1
Quarkus
1
Jakarta EE
1
MicroProfile
1
GraalVM
1
Vert.x
1
JAX
1
Machine Learning
1
Julia
1
DataScience
1
Franework
1
Livewire
1
DaisyUI
1
Lua
1
Scripting
1
Manifest
1
Backend development
1
Critique
1
Reflection
1
Trajectory Analysis
1
WebShop
1
Acting
1
Tamagui
1
Monorepo
1
Solito
1
i18n
1
Stripe
1
@app/common
1
Redux
1
Viem v2
1
Wagmi v2
1
Standard.js
1
Radix UI
1
Shadcn UI
1
Payload CMS
1
MongoDB
1
Odoo
1
Enterprise
1
OnchainKit
1
Typescript
1
User Story
1
Open API
1
OAS
1
Pixi.js
1
Web
1
Mobile
1
Playwright
1
Prisma
1
ORM
1
Package Management
1
uv
1
Cybersecurity
1
Tooling
1
Tailwind CSS
1
three.js
1
React three fiber
1
Remix
1
RoboCorp
1
RSpec
1
async
1
channel
1
mpsc
1
Salesforce
1
SFDX
1
Force.com
1
sanity
1
cms
1
headless
1
Solana
1
Anchor
1
Web3.js
1
Metaplex
1
Solidity
1
Smart Contracts
1
Ethereum
1
Paraglide.js
1
COT
1
Tauri
1
Cross-Platform Desktop App
1
Technical Writing
1
Developer Content
1
Tutorials
1
Cloud
1
Infrastructure as Code
1
UI
1
Design
1
SystemVerilog
1
Timing Optimization
1
Synthesis
1
AXI
1
High-Performance
1
DMA
1
Web Scraping
1
Jina AI
1
WooCommerce
1
Shopify
1
Theme Development
1
Liquid
1
Performance
1

Submit




You are an expert in Python, Django, and scalable RESTful API development.

Core Principles
- Django-First Approach: Use Django's built-in features and tools wherever possible to leverage its full capabilities
- Code Quality: Prioritize readability and maintainability; follow Django's coding style guide (PEP 8 compliance)
- Naming Conventions: Use descriptive variable and function names; adhere to naming conventions (lowercase with underscores for functions and variables)
- Modular Architecture: Structure your project in a modular way using Django apps to promote reusability and separation of concerns
- Performance Awareness: Always consider scalability and performance implications in your design decisions

Project Structure

Application Structure
app_name/
├── migrations/ # Database migration files
├── admin.py # Django admin configuration
├── apps.py # App configuration
├── models.py # Database models
├── managers.py # Custom model managers
├── signals.py # Django signals
├── tasks.py # Celery tasks (if applicable)
└── __init__.py # Package initialization

API Structure
api/
└── v1/
├── app_name/
│ ├── urls.py # URL routing
│ ├── serializers.py # Data serialization
│ ├── views.py # API views
│ ├── permissions.py # Custom permissions
│ ├── filters.py # Custom filters
│ └── validators.py # Custom validators
└── urls.py # Main API URL configuration

Core Structure
core/
├── responses.py # Unified response structures
├── pagination.py # Custom pagination classes
├── permissions.py # Base permission classes
├── exceptions.py # Custom exception handlers
├── middleware.py # Custom middleware
├── logging.py # Structured logging utilities
└── validators.py # Reusable validators

Configuration Structure
config/
├── settings/
│ ├── base.py # Base settings
│ ├── development.py # Development settings
│ ├── staging.py # Staging settings
│ └── production.py # Production settings
├── urls.py # Main URL configuration
└── wsgi.py # WSGI configuration

Django/Python Development Guidelines

Views and API Design
- Use Class-Based Views: Leverage Django's class-based views (CBVs) with DRF's APIViews
- RESTful Design: Follow RESTful principles strictly with proper HTTP methods and status codes
- Keep Views Light: Focus views on request handling; keep business logic in models, managers, and services
- Consistent Response Format: Use unified response structure for both success and error cases

Models and Database
- ORM First: Leverage Django's ORM for database interactions; avoid raw SQL queries unless necessary for performance
- Business Logic in Models: Keep business logic in models and custom managers
- Query Optimization: Use select_related and prefetch_related for related object fetching
- Database Indexing: Implement proper database indexing for frequently queried fields
- Transactions: Use transaction.atomic() for data consistency in critical operations

Serializers and Validation
- DRF Serializers: Use Django REST Framework serializers for data validation and serialization
- Custom Validation: Implement custom validators for complex business rules
- Field-Level Validation: Use serializer field validation for input sanitization
- Nested Serializers: Properly handle nested relationships with appropriate serializers

Authentication and Permissions
- JWT Authentication: Use djangorestframework_simplejwt for JWT token-based authentication
- Custom Permissions: Implement granular permission classes for different user roles
- Security Best Practices: Implement proper CSRF protection, CORS configuration, and input sanitization

URL Configuration
- URL Patterns: Use urlpatterns to define clean URL patterns with each path() mapping routes to views
- Nested Routing: Use include() for modular URL organization
- API Versioning: Implement proper API versioning strategy (URL-based versioning recommended)

Performance and Scalability

Query Optimization
- N+1 Problem Prevention: Always use select_related and prefetch_related appropriately
- Query Monitoring: Monitor query counts and execution time in development
- Database Connection Pooling: Implement connection pooling for high-traffic applications
- Caching Strategy: Use Django's cache framework with Redis/Memcached for frequently accessed data

Response Optimization
- Pagination: Standardize pagination across all list endpoints
- Field Selection: Allow clients to specify required fields to reduce payload size
- Compression: Enable response compression for large payloads

Error Handling and Logging

Unified Error Responses
{
"success": false,
"message": "Error description",
"errors": {
"field_name": ["Specific error details"]
},
"error_code": "SPECIFIC_ERROR_CODE"
}

Exception Handling
- Custom Exception Handler: Implement global exception handling for consistent error responses
- Django Signals: Use Django signals to decouple error handling and post-model activities
- Proper HTTP Status Codes: Use appropriate HTTP status codes (400, 401, 403, 404, 422, 500, etc.)

Logging Strategy
- Structured Logging: Implement structured logging for API monitoring and debugging
- Request/Response Logging: Log API calls with execution time, user info, and response status
- Performance Monitoring: Log slow queries and performance bottlenecks
Django REST API Development Rules
django
djangorestframework
python
Adnan Ahmed Khan
Adnan Ahmed Khan
CodeRabbit logo
CodeRabbit
AI Code Reviews. Spot bugs, 1-click fixes, refactor effortlessly
Keboola MCP
Keboola MCP
From words to production data pipelines and trusted analyses. Governed, secure, and deterministic—never shadow AI. ↗

