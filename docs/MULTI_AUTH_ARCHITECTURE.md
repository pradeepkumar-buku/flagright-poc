# Multi-Tenant Authentication Service - Architecture Document

## 1. High-Level Architecture Overview

### Business Domain
The Multi-Tenant Authentication Service is a centralized authentication and authorization system for BukuWarung's ecosystem, providing secure user identity management across multiple client applications and business domains.

### Core Problem
This system solves the challenge of managing user authentication, authorization, and session management across multiple client applications (BukuWarung, Rafana, SCF, BukuPay, etc.) while ensuring security through multi-factor authentication, device fingerprinting, and fraud prevention.

### Primary Use Cases
- **User Authentication**: OTP-based, password-based, and PIN-based authentication flows
- **Multi-Tenant Support**: Serving multiple client applications with isolated configurations
- **Two-Factor Authentication**: PIN and OTP-based 2FA for enhanced security
- **Device Management**: Device fingerprinting, blacklisting, and trust scoring
- **Role-Based Access Control**: Fine-grained permission management through RBAC
- **Session Management**: JWT token generation, validation, and refresh mechanisms
- **User Profile Management**: KYC tier management, user location tracking, company associations

### Expected Scale & Business Impact
- **Multi-client support**: Handles authentication for multiple BukuWarung products (Main app, Rafana, SCF, BukuPay, Partner apps)
- **High availability**: Configured with connection pools (15-75 connections), Redis clustering, and Kafka for async processing
- **Security-first**: Implements device blacklisting, fraud detection via Bureau integration, concurrent login prevention

### Architectural Style
**Monolithic Spring Boot Application** with:
- RESTful API architecture
- Event-driven communication via Kafka
- Cache-aside pattern using Redis
- Database-per-service pattern (dedicated PostgreSQL)

## 2. System Architecture Diagram

```mermaid
graph TB
    subgraph "Client Applications"
        BWApp[BukuWarung App]
        Rafana[Rafana]
        SCF[SCF]
        BukuPay[BukuPay]
        Partners[Partner Apps]
    end

    subgraph "Multi-Tenant Auth Service"
        subgraph "API Layer"
            AuthAPI[Authentication APIs]
            UserAPI[User Management APIs]
            DeviceAPI[Device Management APIs]
            RBACApi[RBAC APIs]
            AdminAPI[Admin APIs]
        end
        
        subgraph "Business Logic"
            AuthService[Auth Service]
            OTPService[OTP Service]
            UserService[User Service]
            DeviceService[Device Service]
            BureauService[Bureau Service]
            RoleService[Role Service]
        end
        
        subgraph "Security Layer"
            JWTHandler[JWT Handler]
            DeviceValidator[Device Validator]
            BlacklistChecker[Blacklist Checker]
        end
    end

    subgraph "External Services"
        Firebase[Firebase Auth]
        Twilio[Twilio SMS]
        MessageBird[MessageBird SMS]
        NotificationSvc[Notification Service]
        JanusSvc[Janus Service]
        PaymentSvc[Payment Service]
        BankingSvc[Banking Service]
        BNPLSvc[BNPL Service]
        BureauAPI[Bureau API]
        BlackHole[BlackHole Service]
    end

    subgraph "Data Layer"
        PostgreSQL[(PostgreSQL)]
        RedisCluster[(Redis Cluster)]
    end

    subgraph "Message Queue"
        Kafka[Apache Kafka]
    end

    BWApp --> AuthAPI
    Rafana --> AuthAPI
    SCF --> AuthAPI
    BukuPay --> AuthAPI
    Partners --> AuthAPI

    AuthAPI --> AuthService
    UserAPI --> UserService
    DeviceAPI --> DeviceService
    RBACApi --> RoleService
    AdminAPI --> AuthService

    AuthService --> JWTHandler
    AuthService --> OTPService
    AuthService --> DeviceValidator
    DeviceService --> BlacklistChecker
    DeviceService --> BureauService

    OTPService --> Twilio
    OTPService --> MessageBird
    AuthService --> Firebase
    UserService --> NotificationSvc
    UserService --> JanusSvc
    UserService --> PaymentSvc
    UserService --> BankingSvc
    UserService --> BNPLSvc
    BureauService --> BureauAPI
    AuthService --> BlackHole

    AuthService --> PostgreSQL
    UserService --> PostgreSQL
    DeviceService --> PostgreSQL
    RoleService --> PostgreSQL
    
    AuthService --> RedisCluster
    UserService --> RedisCluster
    
    UserService --> Kafka
    DeviceService --> Kafka
    BureauService --> Kafka
    
    Kafka --> UserService
```

## 3. Component Breakdown

### API Layer Components

**Authentication Controllers**
- **AuthenticationController**: OTP send/verify, login flows
- **AuthenticationV2Controller**: Enhanced auth flows with device fingerprinting
- **TwoStepAuthenticationController**: PIN-based 2FA management
- **PasswordAuthController**: Password-based authentication
- **StaffLoginController**: Admin staff authentication

**User Management Controllers**
- **UserController/V2/V3**: User profile CRUD operations
- **GuestUserController**: Guest user management
- **DeviceController**: Device registration and management
- **UserEventTrackController**: User activity tracking

**Access Control Controllers**
- **RoleAssignmentController**: RBAC role assignments
- **PermissionController**: Permission management
- **ScopeController**: OAuth-like scope management
- **ClientController**: Multi-tenant client configuration

### Core Services

**AuthService**
- Orchestrates authentication flows
- Manages JWT token lifecycle
- Implements retry logic and rate limiting
- Design Pattern: **Facade Pattern** for complex auth flows

**OtpService**
- OTP generation and validation
- Multi-channel delivery (SMS via Twilio/MessageBird)
- Retry limit enforcement (4 retries, 3 verify attempts)
- Design Pattern: **Strategy Pattern** for SMS provider selection

**DeviceService**
- Device fingerprint management
- Trust scoring via Bureau integration
- Blacklist checking
- Design Pattern: **Chain of Responsibility** for validation pipeline

**UserService**
- User lifecycle management
- Profile updates and KYC tier management
- Company associations for B2B users
- Design Pattern: **Repository Pattern** for data access

### Security Components

**JWT Token Management**
- Token generation with configurable claims
- Refresh token mechanism
- Token validation and expiry handling
- Asymmetric key support via Firebase

**Device Security**
- Bureau integration for device risk scoring
- Blacklist attributes (device ID, IP, phone)
- Concurrent login prevention
- Design Pattern: **Decorator Pattern** for layered security checks

## 4. Directory & Package Structure

```
src/main/java/com/bukuwarung/userservice/
├── api/                    # REST Controllers
│   ├── Authentication*     # Auth endpoints
│   ├── User*              # User management
│   └── *Controller.java   # Various domain controllers
├── client/                 # External service clients
│   ├── BNPLClient         # BNPL integration
│   ├── BlackHoleClient    # Event streaming
│   ├── JanusClient        # Janus service
│   └── NotificationClient # Notification service
├── config/                 # Spring configurations
│   ├── DatabaseConfig     # JPA/Hibernate setup
│   ├── RedisConfig        # Redis/Redisson config
│   ├── KafkaConfig        # Kafka consumer/producer
│   └── SecurityConfig     # Spring Security
├── dto/                    # Data Transfer Objects
│   ├── request/           # API request DTOs
│   └── response/          # API response DTOs
├── entity/                 # JPA Entities
│   ├── User               # Core user entity
│   ├── Client             # Multi-tenant clients
│   ├── Device*            # Device-related entities
│   └── *Entity.java       # Domain entities
├── handlers/               # Business logic handlers
│   ├── AuthHandler        # Auth orchestration
│   └── UserHandler        # User operations
├── repository/             # JPA Repositories
├── service/                # Service layer
│   ├── *Service           # Service interfaces
│   └── *ServiceImpl       # Service implementations
├── util/                   # Utility classes
└── worker/                 # Async workers
    └── KafkaListener      # Kafka consumers
```

### Layering Convention
- **Controller Layer**: HTTP request handling, validation
- **Handler Layer**: Business logic orchestration
- **Service Layer**: Core business logic, transactions
- **Repository Layer**: Data persistence
- **Client Layer**: External service integration

## 5. Dependencies & Technology Stack

### Core Framework
- **Java 21** with preview features
- **Spring Boot 3.3.10**
- **Spring Security** for authentication/authorization
- **Spring Data JPA** with Hibernate 6.6.15

### Data Storage
- **PostgreSQL 42.7.5**: Primary database
- **Redis Cluster** (Redisson 3.44.0): Session cache, distributed locks
- **Flyway**: Database migration management

### Messaging & Events
- **Apache Kafka** (Spring Kafka 3.2.9): Event streaming
- Topics: user_events, device_attributes_events, bureau_fingerprints

### External Integrations
- **Firebase Admin SDK 9.4.3**: Token exchange, custom auth
- **Twilio SDK 10.7.2**: SMS delivery
- **MessageBird API 6.2.5**: SMS fallback
- **AWS Systems Manager**: Secret management
- **OkHttp 4.12.0**: HTTP client

### Security Libraries
- **Auth0 JWT 4.5.0**: JWT token handling
- **SimpleCaptcha 1.2.2**: CAPTCHA generation

### Monitoring & Observability
- **Logback** with Logstash encoder
- **Prometheus** metrics
- **Spring Actuator** health checks
- **DataDog** APM (dd-trace-java 1.53.0)

## 6. Architectural Strengths & Risks

### Strengths

1. **Multi-Tenant Architecture**: Clean client isolation with configurable per-client settings
2. **Comprehensive Security**: Multiple authentication methods, device fingerprinting, fraud detection
3. **Scalability**: Redis clustering, connection pooling, async processing via Kafka
4. **Resilience**: Circuit breaker patterns, retry mechanisms, fallback SMS providers
5. **Audit Trail**: Comprehensive logging, user event tracking, login history

### Risks & Concerns

1. **Monolithic Coupling**: All auth logic in single service - potential bottleneck
2. **Database Schema Complexity**: 70+ tables with complex relationships
3. **External Dependencies**: Heavy reliance on Firebase, Bureau API for critical flows
4. **Secret Management**: Multiple hardcoded tokens in configuration (should use vault)
5. **Migration Debt**: 70+ migration files indicate significant schema evolution

### Areas Requiring Special Care

1. **Concurrent Login Prevention**: Uses optimistic locking - needs careful handling
2. **Device Blacklisting**: Performance impact with large blacklist datasets
3. **JWT Token Rotation**: Refresh token mechanism needs careful state management
4. **Rate Limiting**: Per-client rate limits not clearly defined
5. **Database Connection Pool**: Max 75 connections might bottleneck under load

### Recommendations

1. **Secret Management**: Migrate to HashiCorp Vault or AWS Secrets Manager
2. **Service Decomposition**: Consider extracting device management as microservice
3. **Caching Strategy**: Implement more aggressive caching for user profiles
4. **Database Optimization**: Review indexes, consider read replicas
5. **API Gateway**: Implement rate limiting and circuit breaking at gateway level

## 7. Detailed Flow Diagrams

### 7.1 OTP Authentication Flow

```mermaid
sequenceDiagram
    participant User
    participant ClientApp
    participant AuthAPI
    participant OTPService
    participant DeviceService
    participant SMSProvider
    participant Redis
    participant PostgreSQL
    participant JWTHandler

    User->>ClientApp: Enter phone number
    ClientApp->>AuthAPI: POST /api/v2/auth/otp/send
    AuthAPI->>DeviceService: Validate device fingerprint
    DeviceService->>PostgreSQL: Check device blacklist
    alt Device is blacklisted
        DeviceService-->>AuthAPI: Device blocked
        AuthAPI-->>ClientApp: 403 Forbidden
    else Device is clean
        AuthAPI->>OTPService: Generate OTP
        OTPService->>Redis: Store OTP (TTL: 5 min)
        OTPService->>SMSProvider: Send OTP via SMS
        SMSProvider-->>User: SMS with OTP code
        OTPService-->>AuthAPI: OTP sent successfully
        AuthAPI-->>ClientApp: 200 OK
        
        User->>ClientApp: Enter OTP code
        ClientApp->>AuthAPI: POST /api/v2/auth/otp/verify
        AuthAPI->>OTPService: Validate OTP
        OTPService->>Redis: Check OTP match
        alt OTP is valid
            OTPService->>Redis: Clear OTP
            AuthAPI->>PostgreSQL: Create/update user session
            AuthAPI->>JWTHandler: Generate tokens
            JWTHandler-->>AuthAPI: Access & Refresh tokens
            AuthAPI-->>ClientApp: 200 OK with tokens
        else OTP invalid/expired
            OTPService->>Redis: Increment attempt counter
            alt Max attempts reached (3)
                OTPService->>Redis: Block user temporarily
                AuthAPI-->>ClientApp: 429 Too Many Requests
            else Attempts remaining
                AuthAPI-->>ClientApp: 401 Invalid OTP
            end
        end
    end
```

### 7.2 Password Authentication Flow

```mermaid
sequenceDiagram
    participant User
    participant ClientApp
    participant AuthAPI
    participant AuthService
    participant DeviceValidator
    participant PostgreSQL
    participant Redis
    participant JWTHandler
    participant Kafka

    User->>ClientApp: Enter email/phone + password
    ClientApp->>AuthAPI: POST /api/password/login
    AuthAPI->>DeviceValidator: Check device fingerprint
    DeviceValidator->>PostgreSQL: Query device blacklist
    
    alt Device is suspicious
        DeviceValidator-->>AuthAPI: Require additional verification
        AuthAPI-->>ClientApp: 202 2FA Required
    else Device is trusted
        AuthAPI->>AuthService: Authenticate user
        AuthService->>PostgreSQL: Validate credentials
        alt Invalid credentials
            AuthService->>Redis: Increment failed attempts
            alt Max attempts reached (5)
                AuthService->>PostgreSQL: Lock account
                AuthService->>Kafka: Publish security event
                AuthAPI-->>ClientApp: 423 Account Locked
            else Attempts remaining
                AuthAPI-->>ClientApp: 401 Invalid Credentials
            end
        else Valid credentials
            AuthService->>PostgreSQL: Check concurrent sessions
            alt Concurrent session exists
                AuthService->>PostgreSQL: Invalidate old session
                AuthService->>Redis: Clear old session cache
            end
            AuthService->>PostgreSQL: Create new session
            AuthService->>JWTHandler: Generate tokens
            JWTHandler-->>AuthService: JWT tokens
            AuthService->>Redis: Cache session data
            AuthService->>Kafka: Publish login event
            AuthAPI-->>ClientApp: 200 OK with tokens
        end
    end
```

### 7.3 PIN-based Two-Factor Authentication Flow

```mermaid
sequenceDiagram
    participant User
    participant ClientApp
    participant TwoStepAPI
    participant PINService
    participant Redis
    participant PostgreSQL
    participant NotificationSvc

    Note over User,NotificationSvc: PIN Setup Flow
    User->>ClientApp: Initiate PIN setup
    ClientApp->>TwoStepAPI: POST /api/two-step/pin/setup
    TwoStepAPI->>PostgreSQL: Check user eligibility
    alt User not eligible
        TwoStepAPI-->>ClientApp: 403 Not Eligible
    else User eligible
        User->>ClientApp: Enter new PIN (6 digits)
        ClientApp->>TwoStepAPI: POST /api/two-step/pin/create
        TwoStepAPI->>PINService: Hash PIN (bcrypt)
        PINService->>PostgreSQL: Store hashed PIN
        PINService->>NotificationSvc: Send confirmation
        TwoStepAPI-->>ClientApp: 201 PIN Created
    end

    Note over User,NotificationSvc: PIN Verification During Login
    User->>ClientApp: Complete primary auth
    ClientApp->>TwoStepAPI: POST /api/two-step/verify-required
    TwoStepAPI->>PostgreSQL: Check 2FA settings
    alt 2FA enabled
        TwoStepAPI-->>ClientApp: 202 PIN Required
        User->>ClientApp: Enter PIN
        ClientApp->>TwoStepAPI: POST /api/two-step/pin/verify
        TwoStepAPI->>PINService: Validate PIN
        PINService->>PostgreSQL: Compare hashed PIN
        alt PIN valid
            PINService->>Redis: Mark 2FA complete
            TwoStepAPI-->>ClientApp: 200 Verified
        else PIN invalid
            PINService->>Redis: Increment attempts
            alt Max attempts (3)
                PINService->>PostgreSQL: Lock 2FA
                PINService->>NotificationSvc: Alert user
                TwoStepAPI-->>ClientApp: 423 2FA Locked
            else Attempts remaining
                TwoStepAPI-->>ClientApp: 401 Invalid PIN
            end
        end
    else 2FA disabled
        TwoStepAPI-->>ClientApp: 200 Not Required
    end
```

### 7.4 Device Registration & Trust Flow

```mermaid
sequenceDiagram
    participant ClientApp
    participant DeviceAPI
    participant DeviceService
    participant BureauService
    participant BureauAPI
    participant PostgreSQL
    participant Redis
    participant Kafka

    ClientApp->>DeviceAPI: POST /api/device/register
    Note right of ClientApp: Sends device fingerprint:<br/>- Device ID<br/>- Model/OS<br/>- App version<br/>- IP address

    DeviceAPI->>DeviceService: Process registration
    DeviceService->>PostgreSQL: Check existing device
    
    alt New device
        DeviceService->>BureauService: Request risk score
        BureauService->>BureauAPI: POST /device/fingerprint
        BureauAPI-->>BureauService: Risk score (0-100)
        
        alt High risk (>70)
            BureauService->>PostgreSQL: Add to blacklist
            BureauService->>Kafka: Publish security alert
            DeviceService-->>DeviceAPI: 403 Device Rejected
        else Medium risk (40-70)
            DeviceService->>PostgreSQL: Register with restrictions
            DeviceService->>Redis: Set rate limits
            DeviceService-->>DeviceAPI: 201 Registered (limited)
        else Low risk (<40)
            DeviceService->>PostgreSQL: Register as trusted
            DeviceService->>Redis: Cache device info
            DeviceService->>Kafka: Publish device event
            DeviceService-->>DeviceAPI: 201 Registered
        end
    else Existing device
        DeviceService->>PostgreSQL: Update last seen
        DeviceService->>Redis: Refresh cache
        DeviceService-->>DeviceAPI: 200 Already Registered
    end
```

### 7.5 JWT Token Refresh Flow

```mermaid
sequenceDiagram
    participant ClientApp
    participant AuthAPI
    participant JWTHandler
    participant Firebase
    participant Redis
    participant PostgreSQL

    ClientApp->>AuthAPI: POST /api/auth/refresh
    Note right of ClientApp: Headers:<br/>- Refresh Token<br/>- Client ID

    AuthAPI->>JWTHandler: Validate refresh token
    JWTHandler->>JWTHandler: Verify signature
    
    alt Invalid signature
        JWTHandler-->>AuthAPI: Token invalid
        AuthAPI-->>ClientApp: 401 Unauthorized
    else Valid signature
        JWTHandler->>Redis: Check token blacklist
        alt Token blacklisted
            JWTHandler-->>AuthAPI: Token revoked
            AuthAPI-->>ClientApp: 401 Token Revoked
        else Token valid
            JWTHandler->>PostgreSQL: Validate session
            alt Session expired/invalid
                JWTHandler-->>AuthAPI: Session invalid
                AuthAPI-->>ClientApp: 401 Session Expired
            else Session valid
                JWTHandler->>JWTHandler: Generate new access token
                JWTHandler->>Firebase: Sign with Firebase key (optional)
                Firebase-->>JWTHandler: Signed token
                JWTHandler->>Redis: Update session cache
                JWTHandler->>PostgreSQL: Update token metadata
                JWTHandler-->>AuthAPI: New access token
                AuthAPI-->>ClientApp: 200 OK with new token
            end
        end
    end

    Note over ClientApp,PostgreSQL: Refresh token rotation (optional)
    alt Rotation enabled
        JWTHandler->>JWTHandler: Generate new refresh token
        JWTHandler->>PostgreSQL: Store new refresh token
        JWTHandler->>Redis: Invalidate old refresh token
        AuthAPI-->>ClientApp: New refresh + access tokens
    end
```

### 7.6 User Registration Flow

```mermaid
sequenceDiagram
    participant User
    participant ClientApp
    participant UserAPI
    participant UserService
    participant ValidationService
    participant PostgreSQL
    participant Kafka
    participant ExternalServices

    User->>ClientApp: Fill registration form
    ClientApp->>UserAPI: POST /api/v3/user/register
    Note right of ClientApp: Data:<br/>- Phone/Email<br/>- Name<br/>- Client type<br/>- Location

    UserAPI->>ValidationService: Validate input
    ValidationService->>PostgreSQL: Check duplicate
    
    alt User exists
        ValidationService-->>UserAPI: Conflict
        UserAPI-->>ClientApp: 409 User Exists
    else New user
        UserAPI->>UserService: Create user
        UserService->>PostgreSQL: Begin transaction
        
        UserService->>PostgreSQL: Insert user record
        UserService->>PostgreSQL: Create default roles
        UserService->>PostgreSQL: Set KYC tier (BASIC)
        UserService->>PostgreSQL: Initialize preferences
        
        alt Business user
            UserService->>PostgreSQL: Create company association
            UserService->>ExternalServices: Sync with Payment/Banking
        end
        
        UserService->>PostgreSQL: Commit transaction
        UserService->>Kafka: Publish user.created event
        
        Note over Kafka,ExternalServices: Async processing
        Kafka-->>ExternalServices: Trigger welcome flow
        ExternalServices-->>User: Welcome email/SMS
        
        UserService-->>UserAPI: User created
        UserAPI-->>ClientApp: 201 Created
    end
```

### 7.7 Device Blacklist Check Flow

```mermaid
sequenceDiagram
    participant Request
    participant SecurityFilter
    participant BlacklistService
    participant Redis
    participant PostgreSQL
    participant BureauService
    participant Kafka

    Request->>SecurityFilter: Incoming API request
    SecurityFilter->>SecurityFilter: Extract attributes
    Note right of SecurityFilter: Extract:<br/>- Device ID<br/>- IP Address<br/>- Phone number<br/>- User agent

    SecurityFilter->>BlacklistService: Check blacklist
    
    par Check Redis Cache
        BlacklistService->>Redis: Query cached blacklist
        Redis-->>BlacklistService: Cached results
    and Check Database
        BlacklistService->>PostgreSQL: Query blacklist table
        PostgreSQL-->>BlacklistService: DB results
    end

    alt Found in blacklist
        BlacklistService->>Kafka: Log security event
        BlacklistService-->>SecurityFilter: Blocked
        SecurityFilter-->>Request: 403 Forbidden
    else Not in blacklist
        BlacklistService->>BureauService: Real-time risk check
        BureauService-->>BlacklistService: Risk score
        
        alt High risk detected
            BlacklistService->>PostgreSQL: Add to blacklist
            BlacklistService->>Redis: Update cache
            BlacklistService->>Kafka: Publish threat event
            BlacklistService-->>SecurityFilter: Block
            SecurityFilter-->>Request: 403 Suspicious Activity
        else Low risk
            BlacklistService->>Redis: Update trust score
            BlacklistService-->>SecurityFilter: Allow
            SecurityFilter-->>Request: Continue to API
        end
    end
```

### 7.8 RBAC Authorization Flow

```mermaid
sequenceDiagram
    participant ClientApp
    participant API
    participant AuthFilter
    participant RBACService
    participant Redis
    participant PostgreSQL
    participant JWTHandler

    ClientApp->>API: API Request with JWT
    API->>AuthFilter: Intercept request
    AuthFilter->>JWTHandler: Validate JWT
    JWTHandler-->>AuthFilter: Token claims
    
    AuthFilter->>RBACService: Check permissions
    Note right of AuthFilter: Context:<br/>- User ID<br/>- Client ID<br/>- Resource<br/>- Action

    RBACService->>Redis: Check cached permissions
    alt Cache miss
        RBACService->>PostgreSQL: Load user roles
        PostgreSQL-->>RBACService: Role assignments
        
        RBACService->>PostgreSQL: Load role permissions
        PostgreSQL-->>RBACService: Permission sets
        
        RBACService->>PostgreSQL: Load client scopes
        PostgreSQL-->>RBACService: Client-specific rules
        
        RBACService->>Redis: Cache permissions (TTL: 15min)
    else Cache hit
        Redis-->>RBACService: Cached permissions
    end

    RBACService->>RBACService: Evaluate rules
    Note right of RBACService: Check:<br/>1. User has role<br/>2. Role has permission<br/>3. Client allows scope<br/>4. No explicit deny

    alt Authorized
        RBACService-->>AuthFilter: Granted
        AuthFilter->>API: Continue request
        API-->>ClientApp: 200 Response
    else Unauthorized
        RBACService->>PostgreSQL: Log access attempt
        RBACService-->>AuthFilter: Denied
        AuthFilter-->>ClientApp: 403 Forbidden
    end
```