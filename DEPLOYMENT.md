# ClickUp MCP Bridge - Deployment Guide

## 🚀 Render Deployment Guide

### Prerequisites
- GitHub repository with your FastAPI bridge code
- Render account (free tier available)
- ClickUp API credentials

### Step-by-Step Deployment

#### 1. **Prepare Your Repository**
```bash
# Ensure all files are committed
git add .
git commit -m "Prepare for Render deployment"
git push origin main
```

#### 2. **Deploy to Render**

**Option A: Using render.yaml (Recommended)**
1. Go to [Render Dashboard](https://dashboard.render.com)
2. Click "New" → "Blueprint"
3. Connect your GitHub repository
4. Render will automatically detect the `render.yaml` file
5. Review the configuration and click "Apply"

**Option B: Manual Setup**
1. Go to [Render Dashboard](https://dashboard.render.com)
2. Click "New" → "Web Service"
3. Connect your GitHub repository
4. Configure:
   - **Name**: `clickup-mcp-bridge`
   - **Environment**: `Python 3`
   - **Build Command**: `pip install --upgrade pip && pip install -r requirements.txt`
   - **Start Command**: `python -m uvicorn main_remote:app --host 0.0.0.0 --port $PORT`

#### 3. **Set Environment Variables**
In Render dashboard, go to your service → Environment tab:

```
SERVER_URL=https://clickup-mcp-1.onrender.com
TRANSPORT_TYPE=sse
AUTH_TOKEN=""
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

#### 4. **Configure Health Checks**
- **Health Check Path**: `/health`
- **Health Check Grace Period**: 60 seconds

#### 5. **Test Deployment**
Once deployed, test your endpoints:

```bash
# Health check
curl https://your-app-name.onrender.com/health

# Tools with auth
curl -H "X-ClickUp-API-Key: your_api_key" \
     -H "X-ClickUp-Team-ID: your_team_id" \
     https://your-app-name.onrender.com/tools-with-auth
```

### 🔧 Configuration Options

#### Environment Variables
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SERVER_URL` | ✅ | - | ClickUp MCP server URL |
| `TRANSPORT_TYPE` | ✅ | `sse` | Connection type (`sse`, `streamable_http`) |
| `AUTH_TOKEN` | ❌ | `""` | Bearer token for MCP server |
| `ANTHROPIC_API_KEY` | ⚠️ | - | Required for `/query` endpoints |
| `PORT` | ❌ | `8000` | Server port (set by Render) |

#### Scaling Configuration
For production use, consider:
- **Plan**: Upgrade from Free to Starter ($7/month) for:
  - No sleeping
  - Custom domains
  - More resources
- **Regions**: Choose closest to your users
- **Auto-deploy**: Enable for automatic deployments

### 🔐 Security Considerations

1. **API Keys**: Never commit API keys to git
2. **CORS**: Current config allows all origins - restrict in production
3. **Rate Limiting**: Consider adding rate limiting for production
4. **HTTPS**: Render provides HTTPS by default

### 📊 Monitoring

#### Health Monitoring
- **Health Endpoint**: `/health`
- **Metrics**: Available in Render dashboard
- **Logs**: Real-time logs in Render dashboard

#### Custom Monitoring
```python
# Add to your endpoints for monitoring
import time
from datetime import datetime

@app.middleware("http")
async def log_requests(request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    print(f"{datetime.now()}: {request.method} {request.url} - {response.status_code} - {process_time:.2f}s")
    return response
```

### 🚨 Troubleshooting

#### Common Issues

1. **Build Failures**
   ```bash
   # Check requirements.txt
   pip install -r requirements.txt
   ```

2. **Environment Variable Issues**
   ```bash
   # Test locally first
   export SERVER_URL="https://clickup-mcp-1.onrender.com"
   python main_remote.py
   ```

3. **Connection Issues**
   ```bash
   # Test MCP server connectivity
   curl https://clickup-mcp-1.onrender.com/health
   ```

4. **Memory Issues**
   - Upgrade to Starter plan for more memory
   - Optimize imports and dependencies

#### Debug Mode
Add to your main file for debugging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 📱 Client Integration

Once deployed, integrate with your applications:

```javascript
// Frontend JavaScript example
const API_BASE = 'https://your-app-name.onrender.com';

async function queryClickUp(question) {
    const response = await fetch(`${API_BASE}/query-with-auth`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-ClickUp-API-Key': 'your_api_key',
            'X-ClickUp-Team-ID': 'your_team_id'
        },
        body: JSON.stringify({ query: question })
    });
    return response.json();
}
```

### 📞 Support

- **Render Documentation**: https://render.com/docs
- **GitHub Issues**: Create issues in your repository
- **Discord/Slack**: Share deployment URL for testing

---

**Ready to deploy! 🚀**
