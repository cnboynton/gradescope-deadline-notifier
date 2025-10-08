#!/usr/bin/env python3

import subprocess
from real_gradescope_api import RealGradescopeAPI, setup_credentials, install_dependencies


def notify(title, message):
    """Send macOS notification"""
    print(f"\n{title}: {message}")
    try:
        subprocess.run([
            "osascript", "-e",
            f'display notification "{message}" with title "{title}"'
        ], capture_output=True, check=True)
    except:
        pass


def main():
    install_dependencies()
    
    email, password = setup_credentials()
    if not email or not password:
        return
    
    api = RealGradescopeAPI(email, password, headless=True)
    
    try:
        if not api.login():
            print("Login failed")
            return
        
        courses = api.get_courses()
        if not courses:
            print("No courses found")
            return
        
        for course in courses:
            try:
                assignments = api.get_assignments(course.id)
                for assignment in assignments:
                    notify(
                        f"{course.name}: {assignment.name}",
                        f"Due {assignment.due_date}"
                    )
            except Exception as e:
                print(f"Error: {e}")
                
    finally:
        api.close()


if __name__ == "__main__":
    main()
