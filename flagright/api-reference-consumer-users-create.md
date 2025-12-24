# Create a Consumer User API

## Endpoint Details
- **Method**: POST
- **URL**: `https://sandbox.api.flagright.com/consumer/users`
- **Content-Type**: `application/json`

## Overview
The `/consumer/user` endpoint allows you to create and verify a consumer user entity in the Flagright system. Not all fields are mandatory; you only need to pass relevant fields for your compliance setup.

## Mandatory Fields
1. `userId`: Unique identifier for the user
2. `createdTimestamp`: UNIX timestamp in milliseconds for user creation

## Query Parameters
- `lockCraRiskLevel`: Boolean to lock CRA risk level
- `lockKycRiskLevel`: Boolean to lock KYC risk level
- `validateUserId`: Boolean to validate user ID

## Request Body Structure
The request body follows a comprehensive `User` schema with optional fields including:
- User Details
- Legal Documents
- Contact Information
- Employment Details
- Transaction Limits
- Risk Assessments
- Compliance Metadata

## Response
A successful request returns:
- `userId`
- `riskScoreDetails`
- `hitRules`
- `executedRules`
- `message`

## SDK Code Examples
The documentation provides implementation examples in multiple languages:
- Python
- TypeScript
- Go
- Ruby
- Java
- PHP
- C#
- Swift

## Key Compliance Features
- Risk level assessment
- Sanctions screening
- PEP (Politically Exposed Person) checks
- Adverse media monitoring