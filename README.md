# Git Dashboard

A real-time web dashboard for monitoring GitHub pull requests and repository activity across multiple repositories and team members.

## 🚀 Features

- **Real-time Updates**: Live WebSocket connection for instant updates
- **Multi-Repository Monitoring**: Track pull requests across multiple repositories
- **Team Member Filtering**: Filter by specific team members
- **Advanced Filtering**: Filter by author, repository, status, and attention needs
- **Interactive UI**: Modern, responsive web interface with DataTables
- **Authentication Support**: GitHub token-based authentication
- **Configurable**: Easy configuration via YAML file

## 📋 Prerequisites

- Python 3.8+
- GitHub Personal Access Token (for private repositories)

## 🛠️ Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd git-dashboard
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## ⚙️ Configuration

### 1. GitHub Token Setup

Create a GitHub Personal Access Token:
1. Go to [GitHub Settings → Developer settings → Personal access tokens](https://github.com/settings/tokens)
2. Generate a new token (classic)
3. Select scopes: `repo`, `read:org`, `read:user`
4. Copy the token

### 2. Configure the Dashboard

Edit `config.yaml` with your settings:

```yaml
# GitHub Personal Access Token
github_token: "your_github_token_here"

# Server configuration
port: 8000
refresh_interval: 300  # 5 minutes

# Repositories to monitor
repositories:
  - "owner/repo-name"
  - "another-owner/another-repo"

# Team members to track
team_members:
  - "github-username-1"
  - "github-username-2"
```

### 3. Environment Variables (Optional)

You can also use environment variables for configuration:

```bash
export GITHUB_TOKEN="your_github_token_here"
export GITHUB_PORT="8000"
export GITHUB_REFRESH_INTERVAL="300"
```

## 🚀 Usage

### Start the Dashboard

```bash
python main.py
```

The dashboard will be available at: `http://localhost:8000`

### Development Mode

For development with auto-reload:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 📊 Dashboard Features

### Real-time Monitoring
- Live updates via WebSocket connection
- Automatic refresh every 5 minutes (configurable)
- Real-time pull request status changes

### Filtering Options
- **By Author**: Filter pull requests by specific team members
- **By Repository**: Focus on specific repositories
- **By Status**: Open, merged, or closed pull requests
- **By Attention**: Show pull requests needing attention

### Statistics Overview
- Total pull requests count
- Open pull requests
- Merged pull requests
- Closed pull requests
- Average review time
- Team activity metrics

## 🔧 API Endpoints

### WebSocket
- `/ws` - Real-time data updates

### REST API
- `GET /api/data` - Get all dashboard data
- `GET /api/config` - Get current configuration
- `GET /api/filtered-data` - Get filtered data with query parameters
- `POST /api/config` - Update configuration

### Query Parameters for Filtering
- `author` - Filter by GitHub username
- `repo` - Filter by repository name
- `status` - Filter by PR status (open/merged/closed)
- `needs_attention` - Filter by attention status (true/false)

## 🏗️ Project Structure

```
git-dashboard/
├── main.py                 # FastAPI application
├── config.yaml             # Configuration file (create from template)
├── config.example.yaml     # Configuration template
├── requirements.txt        # Python dependencies
├── .gitignore             # Git ignore rules
├── .git/hooks/pre-commit  # Security pre-commit hook
├── frontend/
│   └── index.html         # Web interface
└── README.md              # This file
```

## 🔒 Security

### Pre-commit Security Checks
This project includes a pre-commit hook that automatically checks for:
- GitHub tokens (all types: ghp*, gho*, ghu*, ghs*, ghr*)
- API keys and secrets
- Private keys and certificates
- Database connection strings
- Large files (>10MB)

The hook will prevent commits if sensitive data is detected.

### Best Practices
1. **Use Environment Variables**: Never commit tokens to version control
2. **Token Permissions**: Use tokens with minimal required permissions
3. **Regular Rotation**: Update tokens periodically
4. **Private Repositories**: Ensure token has access to private repositories
5. **Use Config Template**: Copy `config.example.yaml` to `config.yaml` and update

### Token Scopes Required
- `repo` - Full access to repositories
- `read:org` - Read organization data
- `read:user` - Read user profile data

### Configuration Security
```bash
# Recommended: Use environment variables
export GITHUB_TOKEN="your_github_token_here"
python main.py

# Alternative: Use config file (be careful!)
cp config.example.yaml config.yaml
# Edit config.yaml with your settings
python main.py
```

## 🐛 Troubleshooting

### Common Issues

**Authentication Failed (401)**
- Check if your GitHub token is valid
- Ensure token has required scopes
- Verify token hasn't expired

**Repository Not Found (404)**
- Check repository name format (owner/repo-name)
- Ensure repository exists and is accessible
- Verify token has access to private repositories

**Rate Limit Exceeded (429)**
- GitHub API has rate limits
- Application automatically waits and retries
- Consider using a token with higher rate limits

**Access Denied (403)**
- Repository might be private
- Token lacks repository access permissions
- Check organization membership

## 📝 Logging

The application provides detailed logging:
- API request status
- Authentication issues
- Rate limiting warnings
- Error details for debugging

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
1. Check the troubleshooting section
2. Review GitHub API documentation
3. Open an issue in the repository

---

**Note**: This dashboard is designed for internal team use. Ensure proper access controls when deploying in production environments. # Test comment
