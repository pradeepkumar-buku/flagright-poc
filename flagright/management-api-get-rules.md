# Rule - List API Endpoint

## Overview
The "Rule - List" endpoint retrieves all rule templates supported by Flagright.

## Endpoint Details
- **Method**: GET
- **URL**: `https://sandbox.api.flagright.com/management/rules`
- **Authentication**: Requires `x-api-key` header

## Key Characteristics of Rules
- Unique identifier format: `R-{X}` (where X is an integer)
- Contains `parametersSchema` using JSON Schema
- Includes default values for:
  - Name
  - Description
  - Parameters
  - Actions
  - Risk level configurations

## Important Notes
- Rules are read-only and provided by Flagright
- Rule instances can be manipulated, not the rule templates
- For rule updates or new rules, contact Flagright team

## Request Requirements
- Must include `x-api-key` in request headers

## Response
Returns an array of Rule objects with comprehensive details about each rule template.

## SDK Examples
Provided code examples in multiple languages including:
- Python
- JavaScript
- Go
- Ruby
- Java
- PHP
- C#
- Swift

## Detailed Rule Object Structure
Includes fields like:
- `id`
- `type`
- `name`
- `description`
- `defaultAction`
- `labels`
- `defaultNature`
- `defaultCasePriority`