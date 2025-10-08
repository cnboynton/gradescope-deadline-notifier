"""
Real Gradescope API implementation using web scraping
This will actually log into your Gradescope account and fetch real data.
"""

import time
import json
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    print("⚠️  Selenium not installed. Install with: pip3 install selenium")

@dataclass
class Course:
    id: str
    name: str
    url: str

@dataclass
class Assignment:
    name: str
    due_date: str
    id: str
    url: str

class RealGradescopeAPI:
    """
    Real Gradescope API that logs into your account and fetches actual data.
    
    Requirements:
    1. Install selenium: pip3 install selenium
    2. Install ChromeDriver (or use webdriver-manager)
    3. Provide your Gradescope credentials
    """
    
    def __init__(self, email: str = None, password: str = None, headless: bool = True):
        self.email = email
        self.password = password
        self.headless = headless
        self.driver = None
        
        if not SELENIUM_AVAILABLE:
            raise ImportError("Selenium is required. Install with: pip3 install selenium")
    
    def setup_driver(self):
        """Set up Chrome driver with appropriate options"""
        try:
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            
            # Try to use webdriver-manager for automatic driver management
            try:
                from webdriver_manager.chrome import ChromeDriverManager
                from selenium.webdriver.chrome.service import Service
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
            except ImportError:
                # Fallback to system ChromeDriver
                self.driver = webdriver.Chrome(options=chrome_options)
                
            return True
        except Exception as e:
            print(f"❌ Failed to setup Chrome driver: {e}")
            print("💡 Install ChromeDriver or use: pip3 install webdriver-manager")
            return False
    
    def login(self) -> bool:
        """
        Log into Gradescope with provided credentials
        """
        if not self.setup_driver():
            return False
            
        try:
            print("🔐 Logging into Gradescope...")
            self.driver.get("https://www.gradescope.com/login")
            
            # Wait for login form
            wait = WebDriverWait(self.driver, 10)
            
            # Enter email
            email_input = wait.until(EC.presence_of_element_located((By.NAME, "session[email]")))
            email_input.send_keys(self.email)
            
            # Enter password
            password_input = self.driver.find_element(By.NAME, "session[password]")
            password_input.send_keys(self.password)
            
            # Click login button
            login_button = self.driver.find_element(By.XPATH, "//input[@type='submit']")
            login_button.click()
            
            # Wait for redirect to dashboard
            wait.until(EC.url_contains("gradescope.com"))
            
            # Check if login was successful
            if "login" not in self.driver.current_url.lower():
                print("✅ Successfully logged into Gradescope!")
                return True
            else:
                print("❌ Login failed - check your credentials")
                return False
                
        except TimeoutException:
            print("❌ Login timeout - check your internet connection")
            return False
        except Exception as e:
            print(f"❌ Login error: {e}")
            return False
    
    def get_courses(self) -> List[Course]:
        """
        Fetch all courses from Gradescope dashboard
        """
        if not self.driver:
            return []
            
        try:
            print("📚 Fetching courses...")
            self.driver.get("https://www.gradescope.com/account")
            
            wait = WebDriverWait(self.driver, 10)
            courses = []
            
            # Look for course links
            course_elements = wait.until(EC.presence_of_all_elements_located(
                (By.XPATH, "//a[contains(@href, '/courses/') and contains(@class, 'courseBox')]")
            ))
            
            for element in course_elements:
                course_name = element.text.strip()
                course_url = element.get_attribute('href')
                course_id = course_url.split('/')[-1] if course_url else ""
                
                if course_name:
                    courses.append(Course(
                        id=course_id,
                        name=course_name,
                        url=course_url
                    ))
            
            print(f"📖 Found {len(courses)} courses")
            return courses
            
        except TimeoutException:
            print("❌ Timeout while fetching courses")
            return []
        except Exception as e:
            print(f"❌ Error fetching courses: {e}")
            return []
    
    def get_assignments(self, course_id: str) -> List[Assignment]:
        """
        Fetch assignments for a specific course with improved error handling
        """
        if not self.driver:
            return []
            
        try:
            course_url = f"https://www.gradescope.com/courses/{course_id}"
            print(f"📝 Fetching assignments from {course_url}")
            self.driver.get(course_url)
            
            # Wait for page to load
            time.sleep(3)
            
            wait = WebDriverWait(self.driver, 15)
            assignments = []
            
            # Try multiple selectors for assignment rows
            assignment_selectors = [
                "//tr[contains(@class, 'tableRow')]",
                "//tr[contains(@class, 'table--row')]", 
                "//div[contains(@class, 'assignment')]",
                "//a[contains(@href, '/assignments/')]",
                "//div[contains(@class, 'assignmentRow')]"
            ]
            
            assignment_rows = []
            for selector in assignment_selectors:
                try:
                    assignment_rows = self.driver.find_elements(By.XPATH, selector)
                    if assignment_rows:
                        print(f"   Found assignments using selector: {selector}")
                        break
                except:
                    continue
            
            if not assignment_rows:
                print(f"   ⚠️  No assignment elements found - page might be different")
                # Try to get page source for debugging
                page_title = self.driver.title
                print(f"   Page title: {page_title}")
                return []
            
            for row in assignment_rows[:10]:  # Limit to first 10 to avoid timeout
                try:
                    assignment_name = ""
                    assignment_url = ""
                    due_date = "No due date"
                    
                    # Try multiple ways to extract assignment name
                    name_selectors = [
                        ".//a[contains(@class, 'table--primaryLink')]",
                        ".//a[contains(@href, '/assignments/')]",
                        ".//span[contains(@class, 'assignment')]",
                        ".//td[1]//a",
                        ".//div[contains(@class, 'assignment')]//a"
                    ]
                    
                    for name_selector in name_selectors:
                        try:
                            name_element = row.find_element(By.XPATH, name_selector)
                            assignment_name = name_element.text.strip()
                            assignment_url = name_element.get_attribute('href') or ""
                            if assignment_name:
                                break
                        except:
                            continue
                    
                    # Try to extract due date
                    date_selectors = [
                        ".//td[contains(@class, 'table--dueDate')]",
                        ".//span[contains(@class, 'due')]",
                        ".//div[contains(@class, 'due')]",
                        ".//td[contains(text(), '/')]"  # Date-like format
                    ]
                    
                    for date_selector in date_selectors:
                        try:
                            date_element = row.find_element(By.XPATH, date_selector)
                            due_date = date_element.text.strip()
                            if due_date and len(due_date) > 3:  # Reasonable date length
                                break
                        except:
                            continue
                    
                    if assignment_name and len(assignment_name) > 2:
                        assignments.append(Assignment(
                            id=assignment_url.split('/')[-1] if assignment_url else f"assignment_{len(assignments)}",
                            name=assignment_name,
                            due_date=due_date,
                            url=assignment_url
                        ))
                        
                except Exception as e:
                    print(f"   ⚠️  Error processing assignment row: {e}")
                    continue
            
            print(f"   Found {len(assignments)} assignments")
            return assignments
            
        except TimeoutException:
            print(f"❌ Timeout while fetching assignments for course {course_id}")
            print("   💡 This might be due to slow page loading or different page structure")
            return []
        except Exception as e:
            print(f"❌ Error fetching assignments for course {course_id}: {e}")
            return []
    
    def close(self):
        """Close the browser driver"""
        if self.driver:
            self.driver.quit()
            self.driver = None

def setup_credentials():
    """
    Interactive setup for Gradescope credentials
    """
    print("🔐 Gradescope Authentication Setup")
    print("=" * 40)
    
    email = input("Enter your Gradescope email: ").strip()
    if not email:
        print("❌ Email is required")
        return None, None
    
    password = input("Enter your Gradescope password: ").strip()
    if not password:
        print("❌ Password is required")
        return None, None
    
    print("✅ Credentials saved (not stored permanently)")
    return email, password

def install_dependencies():
    """
    Check and install required dependencies
    """
    print("📦 Checking dependencies...")
    
    try:
        import selenium
        print("✅ Selenium is installed")
    except ImportError:
        print("❌ Selenium not found. Installing...")
        import subprocess
        subprocess.run(["pip3", "install", "selenium"], check=True)
        print("✅ Selenium installed")
    
    try:
        import webdriver_manager
        print("✅ WebDriver Manager is installed")
    except ImportError:
        print("❌ WebDriver Manager not found. Installing...")
        import subprocess
        subprocess.run(["pip3", "install", "webdriver-manager"], check=True)
        print("✅ WebDriver Manager installed")

if __name__ == "__main__":
    # Test the real API
    print("🧪 Testing Real Gradescope API")
    
    # Install dependencies
    install_dependencies()
    
    # Get credentials
    email, password = setup_credentials()
    if not email or not password:
        print("❌ Setup cancelled")
        exit(1)
    
    # Create API instance
    api = RealGradescopeAPI(email, password, headless=False)  # Set to True for headless mode
    
    try:
        # Login
        if api.login():
            # Get courses
            courses = api.get_courses()
            for course in courses[:2]:  # Test first 2 courses
                print(f"Course: {course.name}")
                assignments = api.get_assignments(course.id)
                for assignment in assignments[:3]:  # Test first 3 assignments
                    print(f"  Assignment: {assignment.name} - Due: {assignment.due_date}")
        else:
            print("❌ Failed to login")
    finally:
        api.close()
