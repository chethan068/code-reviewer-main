import json
import os
from pydriller import Repository

# Repositories for ALL major languages supported by feature_extractor
REPOS = {
    'Java': ["https://github.com/apache/commons-lang.git"],
    'Python': ["https://github.com/pallets/flask.git"], 
    'JavaScript': ["https://github.com/axios/axios.git"],
    'TypeScript': ["https://github.com/microsoft/TypeScript.git"],
    'C': ["https://github.com/redis/redis.git"],
    'C++': ["https://github.com/google/leveldb.git"],
    'C#': ["https://github.com/JamesNK/Newtonsoft.Json.git"],
    'Go': ["https://github.com/gin-gonic/gin.git"],
    'Ruby': ["https://github.com/rails/rails.git"],
    'PHP': ["https://github.com/laravel/framework.git"],
    'Rust': ["https://github.com/serde-rs/serde.git"],
    'Kotlin': ["https://github.com/square/okhttp.git"],
    'Swift': ["https://github.com/Alamofire/Alamofire.git"],
    # For HTML/CSS we use a repo rich in both
    'HTML': ["https://github.com/twbs/bootstrap.git"],
    'CSS': ["https://github.com/twbs/bootstrap.git"]
}

BUG_KEYWORDS = ['fix', 'bug', 'resolve', 'patch', 'error']
DATA_DIR = 'data'

def get_change_context(diff_lines, change_type):
    """Helper to extract clean code blocks from diffs."""
    blocks = []
    for line in diff_lines:
        if (change_type == 'added' and line.startswith('+') and not line.startswith('+++')) or \
           (change_type == 'removed' and line.startswith('-') and not line.startswith('---')):
            blocks.append(line[1:])
    return "\n".join(blocks)

def mine_repositories():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

    for language, urls in REPOS.items():
        print(f"\n🚀 Starting mining for {language}...")
        all_changes = []
        
        # Map language to file extensions
        extensions = {
            'Java': '.java', 'Python': '.py', 'JavaScript': '.js', 'TypeScript': '.ts',
            'C': '.c', 'C++': '.cpp', 'C#': '.cs', 'Go': '.go', 'Ruby': '.rb',
            'PHP': '.php', 'Rust': '.rs', 'Kotlin': '.kt', 'Swift': '.swift',
            'HTML': '.html', 'CSS': '.css'
        }
        file_ext = extensions.get(language)

        if not file_ext: continue

        for repo_url in urls:
            print(f"  - Mining {repo_url}...")
            try:
                # Limit commits for speed. Remove count check for production mining.
                count = 0
                for commit in Repository(repo_url, only_modifications_with_file_types=[file_ext]).traverse_commits():
                    if count > 300: break 
                    count += 1
                    
                    if any(kw in commit.msg.lower() for kw in BUG_KEYWORDS):
                        for mod in commit.modified_files:
                            if not mod.filename.endswith(file_ext): continue

                            diff_lines = mod.diff.splitlines()
                            removed = get_change_context(diff_lines, 'removed')
                            added = get_change_context(diff_lines, 'added')

                            if removed and added:
                                all_changes.append({'buggy': removed, 'fixed': added, 'lang': language})
                                
            except Exception as e:
                print(f"    ❌ Error mining {repo_url}: {e}")

        output_file = os.path.join(DATA_DIR, f'bugfix_{language.lower()}.json')
        with open(output_file, 'w') as f:
            json.dump(all_changes, f, indent=2)
        print(f"✅ Saved {len(all_changes)} {language} samples to {output_file}")

if __name__ == '__main__':
    mine_repositories()