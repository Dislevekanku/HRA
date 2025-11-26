# Security & Data Boundaries

This document outlines the security measures, data boundaries, and compliance considerations for the Healthcare Research Agent.

## ⚠️ CRITICAL: No Protected Health Information (PHI)

**This agent is for literature & research workflows ONLY.**

### What This Means

- **DO NOT** paste patient-identifiable information (PHI)
- **DO NOT** include names, dates of birth, medical record numbers, or any patient data
- **DO NOT** use this agent for individual patient queries or clinical decision-making
- **ONLY** use for general research questions and literature review

### What IS Allowed

- General research questions (e.g., "What is the evidence for metformin in type 2 diabetes?")
- PICO framework queries (Population, Intervention, Comparator, Outcome)
- Literature search queries
- Academic research workflows

### What Is NOT Allowed

- Patient names or identifiers
- Dates of birth
- Medical record numbers
- Social Security Numbers
- Specific patient histories or cases
- Any information that could identify an individual patient

## Security Architecture

### 1. API Authentication

**Production**: API key authentication is **REQUIRED** for all endpoints except `/health`.

**Development**: API key is optional for local development.

#### Setup

1. Generate a secure API key:
   ```bash
   # Generate a random 32-character API key
   openssl rand -hex 32
   ```

2. Set in environment variables:
   ```bash
   API_KEY=your-generated-api-key-here
   # Or
   FASTAPI_API_KEY=your-generated-api-key-here
   ```

3. Include in requests:
   ```bash
   curl -H "X-API-Key: your-api-key" \
        -X POST http://localhost:8000/research \
        -H "Content-Type: application/json" \
        -d '{"question": "What is the evidence for metformin?"}'
   ```

### 2. HTTPS Enforcement

**Production**: HTTPS is **REQUIRED**. The API will reject HTTP requests.

**Development**: HTTP is allowed for local development.

HTTPS enforcement is automatic in production deployments (Cloud Run, etc.).

### 3. Row Level Security (RLS)

All Supabase tables use Row Level Security (RLS) to ensure data isolation:

- **Sessions**: Each user can only access their own sessions
- **Memories**: Each user can only access their own memories
- **Research Questions**: Each user can only access their own questions
- **Logs**: Users can only access logs for their own sessions
- **Papers**: Public read-only access (PubMed metadata is public)

#### Setup RLS

Run the RLS policies script in Supabase SQL Editor:

```bash
# Apply RLS policies
psql -h your-supabase-host -U postgres -d postgres -f supabase_rls_policies.sql
```

Or copy the contents of `supabase_rls_policies.sql` into the Supabase SQL Editor.

### 4. PHI Detection

The system automatically detects and rejects potential PHI in queries:

- **SSN patterns**: Social Security Numbers
- **Phone numbers**: Phone number patterns
- **Email addresses**: Email patterns (limited)
- **Dates of birth**: Date patterns (MM/DD/YYYY)
- **Medical record numbers**: MRN patterns
- **Account numbers**: Account number patterns

If PHI is detected, the request is rejected with a clear error message.

## Data Storage

### What We Store

1. **Research Queries**: General research questions (no PHI)
2. **Session IDs**: Session identifiers
3. **Metadata**: 
   - PubMed IDs
   - Paper titles and abstracts (public metadata)
   - Author names (from published papers)
   - Publication years
4. **Evaluation Logs**: System performance metrics
5. **Search History**: Query history for research purposes

### What We Do NOT Store

- Protected Health Information (PHI)
- Patient-identifiable information
- Personal medical records
- Individual patient data
- Any information that could identify a specific patient

### Data Retention

- **Sessions**: Retained per user (users can delete their own sessions)
- **Logs**: Retained for system monitoring and evaluation
- **Papers**: Public metadata, retained indefinitely

## Compliance Considerations

### HIPAA Compliance

**This system is NOT HIPAA-compliant** and should NOT be used for:

- Patient care
- Clinical decision-making
- Processing of Protected Health Information (PHI)
- Any healthcare operations requiring HIPAA compliance

This system is designed for **research and literature review only**.

### GDPR Considerations

- Users can delete their own sessions and data
- Data is isolated per user via RLS
- No PHI is stored

## Security Best Practices

### For Administrators

1. **API Keys**: 
   - Use strong, randomly generated API keys
   - Rotate keys regularly
   - Never commit keys to version control

2. **Environment Variables**:
   - Store all secrets in environment variables
   - Use `.env` files for local development (never commit)
   - Use secure secret management in production

3. **Supabase**:
   - Use Row Level Security (RLS) policies
   - Regularly review access logs
   - Monitor for unauthorized access attempts

4. **Deployment**:
   - Enforce HTTPS in production
   - Use secure headers
   - Implement rate limiting
   - Monitor API usage

### For Users

1. **Query Content**:
   - Only submit general research questions
   - Never include patient information
   - Never include identifiable data

2. **API Keys**:
   - Keep your API keys secure
   - Never share API keys
   - Rotate keys if compromised

3. **Sessions**:
   - Delete sessions when no longer needed
   - Review session history regularly

## Security Features

### Automatic PHI Detection

The system automatically detects and rejects queries containing potential PHI:

```python
# Example: This query would be rejected
{
  "question": "Patient John Doe, DOB 01/15/1980, MRN 12345, has diabetes..."
}

# Example: This query is acceptable
{
  "question": "What is the evidence for metformin in type 2 diabetes?"
}
```

### Input Validation

All user inputs are validated:

- Request body validation
- Query parameter validation
- PHI pattern detection
- Size limits and sanitization

### Error Messages

When PHI is detected, users receive clear, helpful error messages:

```
"This agent is for literature & research workflows ONLY. 
Do not paste patient-identifiable information (PHI). 
Detected potential PHI: ssn, date_of_birth. 
Please rephrase your query to focus on research questions only."
```

## Monitoring & Auditing

### Logging

All requests are logged (with PHI stripped):

- Request timestamps
- User IDs (hashed/anonymized)
- Query types (not content)
- Response status codes
- Error messages (sanitized)

### Access Logs

- API key usage is logged
- Failed authentication attempts are logged
- PHI detection events are logged (without PHI details)

## Incident Response

If PHI is accidentally submitted:

1. **Immediate**: Request is rejected and not processed
2. **Logging**: Incident is logged (without PHI details)
3. **Notification**: Administrators are notified
4. **Review**: Review logs to ensure no PHI was stored

## Support

For security questions or to report security issues:

1. **Do NOT** open public GitHub issues for security concerns
2. Contact the development team directly
3. Include "SECURITY" in the subject line

## References

- [HIPAA Protected Health Information](https://www.hhs.gov/hipaa/for-professionals/privacy/laws-regulations/index.html)
- [Supabase Row Level Security](https://supabase.com/docs/guides/auth/row-level-security)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)

## Changelog

- **2024-11-21**: Initial security documentation
- **2024-11-21**: Added PHI detection and RLS policies
- **2024-11-21**: Added API key authentication

