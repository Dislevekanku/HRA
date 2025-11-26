# Production Setup Guide

## API Key Authentication

### Generate API Key

**Important**: Generate a secure, random API key for production.

#### Option 1: Using Python
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

#### Option 2: Using OpenSSL
```bash
openssl rand -hex 32
```

#### Option 3: Using PowerShell (Windows)
```powershell
-join ((65..90) + (97..122) + (48..57) | Get-Random -Count 32 | ForEach-Object {[char]$_})
```

### Set API Key

#### 1. Add to `.env` file (for local development)

```bash
# Add this to your .env file
API_KEY=your-generated-api-key-here
```

**Example:**
```
API_KEY=88L2tvT4Ow_rexDdM2KYK7gxroy-hDS_AWXjw1bxWOI
```

#### 2. Set in Production Environment

The API key will be automatically loaded from your `.env` file during deployment if you use the deployment scripts.

**For manual deployment:**

```bash
# Cloud Run - set as environment variable
gcloud run services update health-research-agent \
  --set-env-vars API_KEY=your-generated-api-key-here \
  --region us-central1
```

**Or set in Cloud Run console:**
1. Go to Cloud Run → Select your service
2. Click "Edit & Deploy New Revision"
3. Go to "Variables & Secrets" tab
4. Add environment variable:
   - Name: `API_KEY`
   - Value: `your-generated-api-key-here`
5. Click "Deploy"

**For other platforms:**

- **Heroku**: `heroku config:set API_KEY=your-generated-api-key-here`
- **AWS Elastic Beanstalk**: Set in environment configuration
- **Docker**: `docker run -e API_KEY=your-generated-api-key-here ...`
- **Kubernetes**: Set in secrets/configmaps

### Using the API Key

Once set, include the API key in all requests:

#### Using cURL
```bash
curl -H "X-API-Key: your-generated-api-key-here" \
     -X POST https://your-service-url/research \
     -H "Content-Type: application/json" \
     -d '{"question": "What is the evidence for metformin?"}'
```

#### Using Python
```python
import requests

headers = {
    "X-API-Key": "your-generated-api-key-here",
    "Content-Type": "application/json"
}

response = requests.post(
    "https://your-service-url/research",
    headers=headers,
    json={"question": "What is the evidence for metformin?"}
)
```

#### Using JavaScript/TypeScript
```javascript
const response = await fetch('https://your-service-url/research', {
  method: 'POST',
  headers: {
    'X-API-Key': 'your-generated-api-key-here',
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    question: 'What is the evidence for metformin?'
  })
});
```

### Frontend Configuration

Update your frontend to include the API key:

#### Option 1: Environment Variable (Recommended)

Create `.env` in frontend directory:
```bash
VITE_API_KEY=your-generated-api-key-here
```

Then use in frontend code:
```javascript
const API_KEY = import.meta.env.VITE_API_KEY;

const response = await fetch(`${API_BASE}/api/session/${sessionId}/message`, {
  method: 'POST',
  headers: {
    'X-API-Key': API_KEY,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({ message: userMessage })
});
```

**Important**: Never commit API keys to version control. Add `.env` to `.gitignore`.

#### Option 2: Backend Proxy (Alternative)

For better security, proxy API calls through your backend so the API key is never exposed to the frontend.

### Security Best Practices

1. **Never commit API keys to version control**
   - Add `.env` to `.gitignore`
   - Use environment variables or secret management services

2. **Rotate keys regularly**
   - Generate new keys periodically
   - Update all services using the old key
   - Revoke old keys

3. **Use different keys for different environments**
   - Development key
   - Staging key
   - Production key

4. **Store keys securely**
   - Use secret management services (AWS Secrets Manager, Google Secret Manager, etc.)
   - Don't hardcode keys in code
   - Use environment variables or configuration files (not committed)

5. **Monitor API key usage**
   - Log authentication attempts
   - Monitor for suspicious activity
   - Set up alerts for failed authentication

### Testing the API Key

#### Test with health endpoint (no auth required)
```bash
curl https://your-service-url/health
```

#### Test with protected endpoint (auth required)
```bash
# Without API key (should fail)
curl -X POST https://your-service-url/research \
     -H "Content-Type: application/json" \
     -d '{"question": "test"}'
# Expected: 401 Unauthorized

# With API key (should succeed)
curl -H "X-API-Key: your-generated-api-key-here" \
     -X POST https://your-service-url/research \
     -H "Content-Type: application/json" \
     -d '{"question": "What is the evidence for metformin?"}'
# Expected: 200 OK with research results
```

### Troubleshooting

#### Error: "API key is required"
- Make sure `API_KEY` is set in your environment variables
- Check that you're including the `X-API-Key` header in requests
- Verify the API key matches the one set in your environment

#### Error: "Invalid API key"
- Verify the API key is correct (no typos)
- Check that the API key in your environment matches the one in requests
- Ensure there are no extra spaces or characters

#### Error: "API key authentication is required but not configured"
- This is a server configuration error
- In production (`ENV=prod`), an API key MUST be configured
- Set `API_KEY` environment variable in your production environment

### Deployment Checklist

- [ ] Generate a secure API key
- [ ] Add `API_KEY` to `.env` file (for local development)
- [ ] Set `API_KEY` in production environment variables
- [ ] Update frontend to include API key in requests
- [ ] Test API key authentication
- [ ] Document API key location for team members
- [ ] Set up secret rotation schedule
- [ ] Add `.env` to `.gitignore` if not already there

### Next Steps

1. Set up HTTPS enforcement (automatic in Cloud Run)
2. Review [SECURITY.md](SECURITY.md) for complete security documentation
3. Set up Row Level Security (RLS) policies in Supabase
4. Configure monitoring and logging

