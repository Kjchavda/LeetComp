import os
import subprocess
import shutil

def clone_repository():
    # Define directories
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_dir = os.path.join(base_dir, "data", "repo")
    
    print(f"Target directory for clone: {target_dir}")
    
    # If directory already exists and contains files, we don't need to clone again
    if os.path.exists(target_dir) and os.listdir(target_dir):
        print("Repository already cloned locally.")
        return target_dir

    # Create parent data folder if it doesn't exist
    os.makedirs(os.path.dirname(target_dir), exist_ok=True)
    
    repo_url = "https://github.com/snehasishroy/leetcode-companywise-interview-questions.git"
    print(f"Cloning {repo_url}...")
    
    try:
        # Run git clone command
        subprocess.run(
            ["git", "clone", repo_url, target_dir],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        print("Repository successfully cloned!")
    except subprocess.CalledProcessError as e:
        print(f"Error cloning repository: {e.stderr}")
        raise e
        
    return target_dir

if __name__ == "__main__":
    clone_repository()
