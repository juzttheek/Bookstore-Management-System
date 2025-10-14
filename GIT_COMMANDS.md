# Command Guide for GitHub Upload

## Step 1: Configure Git User Information
If this is your first time using Git, set up your username and email:

```powershell
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

## Step 2: Add Files to Staging
This will add all files that are not gitignored:

```powershell
git add .
```

## Step 3: Create Initial Commit
This creates your first commit with all your files:

```powershell
git commit -m "Initial commit: Bookstore Management System"
```

## Step 4: Connect to GitHub Repository
Replace YOUR-USERNAME and YOUR-REPOSITORY with your actual GitHub username and repository name:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
```

## Step 5: Push to GitHub
Push your code to the GitHub repository:

```powershell
git push -u origin master
```

## Step 6: Verify on GitHub
Visit https://github.com/YOUR-USERNAME/YOUR-REPOSITORY to see your uploaded project!

---

Note: If you're asked for credentials when pushing, you'll need to provide your GitHub username and either:
1. Your GitHub password (if you don't have two-factor authentication)
2. A personal access token (if you have two-factor authentication enabled)

To create a personal access token, go to:
GitHub → Settings → Developer settings → Personal access tokens → Generate new token

Make sure to give it appropriate permissions (at minimum, "repo" permissions).