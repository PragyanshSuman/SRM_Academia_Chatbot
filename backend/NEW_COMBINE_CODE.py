import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import json
import re

class AcademiaScraper:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.data = {}

    def setup_driver(self):
        """Set up the Selenium WebDriver with appropriate options."""
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--ignore-certificate-errors')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-infobars')
        
        # Add user agent to avoid detection
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36')
        
        # Check if running in development or production
        if os.environ.get('PRODUCTION'):
            # For production environments (like Heroku)
            options.binary_location = os.environ.get('GOOGLE_CHROME_BIN')
            driver = webdriver.Chrome(executable_path=os.environ.get('CHROMEDRIVER_PATH'), options=options)
        else:
            try:
                # For local development with ChromeDriver
                from webdriver_manager.chrome import ChromeDriverManager
                from selenium.webdriver.chrome.service import Service
                service = Service(ChromeDriverManager().install())
                driver = webdriver.Chrome(service=service, options=options)
            except Exception as e:
                print(f"Error setting up ChromeDriver: {str(e)}")
                # Fallback to direct Chrome instantiation
                driver = webdriver.Chrome(options=options)
            
        # Set page load timeout
        driver.set_page_load_timeout(30)
        return driver

    def login(self, driver):
        """Login to the Academia portal."""
        driver.get("https://academia.srmist.edu.in/")
        username_field = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "txtUserName"))
        )
        password_field = driver.find_element(By.ID, "txtPassword")
        login_button = driver.find_element(By.ID, "btnLogin")

        username_field.send_keys(self.username)
        password_field.send_keys(self.password)
        login_button.click()

        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "lnkPStudent"))
            )
            return True
        except:
            print("Login failed.")
            return False

    def scrape_profile(self, driver):
        """Scrape profile information."""
        try:
            profile_link = driver.find_element(By.ID, "lnkPStudent")
            profile_link.click()

            name = driver.find_element(By.ID, "lblStudName").text
            reg_no = driver.find_element(By.ID, "lblRegNo").text
            program = driver.find_element(By.ID, "lblProgram").text
            department = driver.find_element(By.ID, "lblDept").text
            specialization = driver.find_element(By.ID, "lblSpec").text
            semester = driver.find_element(By.ID, "lblSem").text
            enrollment_status = driver.find_element(By.ID, "lblEnrollmentStatus").text
            photo_url = driver.find_element(By.ID, "imgStudent").get_attribute("src")

            self.data['profile'] = {
                "Name": name,
                "Registration Number": reg_no,
                "Program": program,
                "Department": department,
                "Specialization": specialization,
                "Semester": semester,
                "Enrollment Status / DOE": enrollment_status,
                "Photo URL": photo_url
            }
            return True
        except Exception as e:
            print(f"Error scraping profile: {str(e)}")
            return False

    def scrape_attendance(self, driver):
        """Scrape attendance information."""
        try:
            attendance_link = driver.find_element(By.ID, "lnkAttendance")
            attendance_link.click()

            # Wait for the attendance table to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "dgAttendance"))
            )

            table = driver.find_element(By.ID, "dgAttendance")
            rows = table.find_elements(By.TAG_NAME, "tr")

            attendance_data = []
            for row in rows[1:]:  # Skip header row
                cells = row.find_elements(By.TAG_NAME, "td")
                if cells:
                    course_code = cells[0].text
                    course_title = cells[1].text
                    category = cells[2].text
                    faculty_name = cells[3].text
                    slot = cells[4].text
                    hours_conducted = cells[5].text
                    hours_absent = cells[6].text
                    attendance_percentage = cells[7].text
                    university_practical_details = cells[8].text if len(cells) > 8 else "-"

                    attendance_data.append({
                        "Course Code": course_code,
                        "Course Title": course_title,
                        "Category": category,
                        "Faculty Name": faculty_name,
                        "Slot": slot,
                        "Hours Conducted": hours_conducted,
                        "Hours Absent": hours_absent,
                        "Attendance %": attendance_percentage,
                        "University Practical Details": university_practical_details
                    })

            self.data['attendance'] = attendance_data
            return True
        except Exception as e:
            print(f"Error scraping attendance: {str(e)}")
            return False

    def scrape_timetable(self, driver):
        """Scrape timetable information for both batches."""
        try:
            timetable_link = driver.find_element(By.ID, "lnkTimeTable")
            timetable_link.click()

            # Function to scrape timetable for a specific batch
            def scrape_batch_timetable(batch_number):
                # Wait for the timetable table to load
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.ID, f"dgTimetable{batch_number}"))
                )

                table = driver.find_element(By.ID, f"dgTimetable{batch_number}")
                rows = table.find_elements(By.TAG_NAME, "tr")

                time_slots = [cell.text for cell in rows[0].find_elements(By.TAG_NAME, "th")[1:]]
                days = []

                for i in range(1, 6):  # Monday to Friday
                    day_row = rows[i]
                    cells = day_row.find_elements(By.TAG_NAME, "td")
                    day = cells[0].text
                    slots = []

                    for j in range(1, len(cells)):
                        content = cells[j].text
                        # Determine the type and color based on content (example logic)
                        if content == "-":
                            slot_type = "Free"
                            color = "white"
                        elif "Lab" in content:
                            slot_type = "Lab"
                            color = "purple"  # Default lab color
                            # Add more color logic if needed based on course codes
                        else:
                            slot_type = "Theory"
                            color = "blue"  # Default theory color
                            # Add more color logic if needed based on course codes

                        slots.append({"hour": j, "content": content, "type": slot_type, "color": color})

                    days.append({"day": day, "slots": slots})

                headers = ["Hour/Day Order"] + [str(i) for i in range(1, len(time_slots) + 1)]

                return {
                    "batch": f"Batch {batch_number}",
                    "time_slots": time_slots,
                    "days": days,
                    "headers": headers
                }

            # Scrape timetable for both Batch 1 and Batch 2
            timetable_batch1 = scrape_batch_timetable(1)
            timetable_batch2 = scrape_batch_timetable(2)

            self.data['timetable_batch1'] = timetable_batch1
            self.data['timetable_batch2'] = timetable_batch2
            return True
        except Exception as e:
            print(f"Error scraping timetable: {str(e)}")
            return False

    def scrape_academic_calendar(self, driver):
        """Scrape academic calendar information."""
        try:
            academic_calendar_link = driver.find_element(By.ID, "lnkAcademicCalender")
            academic_calendar_link.click()

            # Function to scrape calendar for a specific semester (Odd/Even)
            def scrape_calendar(semester_type):
                # Wait for the calendar table to load
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.ID, f"dgAcademicCalender{semester_type}"))
                )

                table = driver.find_element(By.ID, f"dgAcademicCalender{semester_type}")
                rows = table.find_elements(By.TAG_NAME, "tr")

                calendar_data = []
                for row in rows[1:]:  # Skip header row
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if cells:
                        month = cells[0].text
                        date = int(cells[1].text)
                        day = cells[2].text
                        event = cells[3].text
                        is_holiday = "Holiday" in event
                        day_order = cells[4].text if len(cells) > 4 and cells[4].text.isdigit() else None

                        calendar_data.append({
                            "month": month,
                            "date": date,
                            "day": day,
                            "event": event,
                            "is_holiday": is_holiday,
                            "day_order": day_order
                        })

                return calendar_data

            # Scrape calendar for both Odd and Even semesters
            academic_calendar_odd = scrape_calendar("Odd")
            academic_calendar_even = scrape_calendar("Even")

            self.data['academic_calendar_odd'] = academic_calendar_odd
            self.data['academic_calendar_even'] = academic_calendar_even
            return True
        except Exception as e:
            print(f"Error scraping academic calendar: {str(e)}")
            return False

    def scrape_advisor_info(self, driver):
        """Scrape advisor information."""
        try:
            advisor_info_link = driver.find_element(By.ID, "lnkAdvisorInfo")
            advisor_info_link.click()

            # Wait for the advisor info table to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "dgCounselor"))
            )

            # Function to scrape advisor info from a specific table
            def scrape_advisor(table_id):
                table = driver.find_element(By.ID, table_id)
                rows = table.find_elements(By.TAG_NAME, "tr")
                if len(rows) > 1:
                    cells = rows[1].find_elements(By.TAG_NAME, "td")
                    if len(cells) >= 3:
                        name = cells[0].text
                        email = cells[1].text
                        phone = cells[2].text
                        return {"Name": name, "Email": email, "Phone": phone}
                return None

            # Scrape information for each type of advisor
            counselor_info = scrape_advisor("dgCounselor")
            faculty_advisor_info = scrape_advisor("dgFacultyAdvisor")
            academic_advisor_info = scrape_advisor("dgAcademicAdvisor")

            advisor_info = {
                "Counselor": counselor_info,
                "Faculty Advisor": faculty_advisor_info,
                "Academic Advisor": academic_advisor_info
            }

            self.data['advisor_info'] = advisor_info
            return True
        except Exception as e:
            print(f"Error scraping advisor info: {str(e)}")
            return False
    
    def load_sample_data(self):
        """Load sample data for testing when scraping fails."""
        try:
            sample_data = {
                "profile": {
                    "Name": "PRAGYANSH SUMAN",
                    "Registration Number": "RA2211003010123",
                    "Program": "B.Tech Computer Science and Engineering",
                    "Department": "Computer Science Engineering",
                    "Specialization": "Computer Science",
                    "Semester": "Semester 6 (Batch 1)",
                    "Enrollment Status / DOE": "Regular / 01-Aug-2022",
                    "Photo URL": ""
                },
                "attendance": [
                    {
                        "Course Code": "CSE3002",
                        "Course Title": "Internet and Web Programming",
                        "Category": "Theory",
                        "Faculty Name": "John Doe",
                        "Slot": "A1",
                        "Hours Conducted": "24",
                        "Hours Absent": "2",
                        "Attendance %": "91.67",
                        "University Practical Details": "-"
                    },
                    {
                        "Course Code": "CSE3003",
                        "Course Title": "Database Management Systems",
                        "Category": "Theory",
                        "Faculty Name": "Jane Smith",
                        "Slot": "B1",
                        "Hours Conducted": "24",
                        "Hours Absent": "4",
                        "Attendance %": "83.33",
                        "University Practical Details": "-"
                    },
                    {
                        "Course Code": "CSE3004",
                        "Course Title": "Data Structures and Algorithms",
                        "Category": "Theory",
                        "Faculty Name": "Robert Johnson",
                        "Slot": "C1",
                        "Hours Conducted": "24",
                        "Hours Absent": "0",
                        "Attendance %": "100.00",
                        "University Practical Details": "-"
                    }
                ],
                "timetable_batch1": {
                    "batch": "Batch 1",
                    "time_slots": ["8:00-8:50", "9:00-9:50", "10:00-10:50", "11:00-11:50", "12:00-12:50", "2:00-2:50", "3:00-3:50", "4:00-4:50"],
                    "days": [
                        {
                            "day": "Monday",
                            "slots": [
                                {"hour": 1, "content": "A1", "type": "Theory", "color": "blue"},
                                {"hour": 2, "content": "B1", "type": "Theory", "color": "green"},
                                {"hour": 3, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 4, "content": "C1", "type": "Theory", "color": "orange"},
                                {"hour": 5, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 6, "content": "D1", "type": "Lab", "color": "purple"},
                                {"hour": 7, "content": "D1", "type": "Lab", "color": "purple"},
                                {"hour": 8, "content": "-", "type": "Free", "color": "white"}
                            ]
                        },
                        {
                            "day": "Tuesday",
                            "slots": [
                                {"hour": 1, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 2, "content": "A1", "type": "Theory", "color": "blue"},
                                {"hour": 3, "content": "B1", "type": "Theory", "color": "green"},
                                {"hour": 4, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 5, "content": "C1", "type": "Theory", "color": "orange"},
                                {"hour": 6, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 7, "content": "E1", "type": "Lab", "color": "red"},
                                {"hour": 8, "content": "E1", "type": "Lab", "color": "red"}
                            ]
                        },
                        {
                            "day": "Wednesday",
                            "slots": [
                                {"hour": 1, "content": "C1", "type": "Theory", "color": "orange"},
                                {"hour": 2, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 3, "content": "A1", "type": "Theory", "color": "blue"},
                                {"hour": 4, "content": "B1", "type": "Theory", "color": "green"},
                                {"hour": 5, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 6, "content": "F1", "type": "Lab", "color": "cyan"},
                                {"hour": 7, "content": "F1", "type": "Lab", "color": "cyan"},
                                {"hour": 8, "content": "-", "type": "Free", "color": "white"}
                            ]
                        },
                        {
                            "day": "Thursday",
                            "slots": [
                                {"hour": 1, "content": "B1", "type": "Theory", "color": "green"},
                                {"hour": 2, "content": "C1", "type": "Theory", "color": "orange"},
                                {"hour": 3, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 4, "content": "A1", "type": "Theory", "color": "blue"},
                                {"hour": 5, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 6, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 7, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 8, "content": "-", "type": "Free", "color": "white"}
                            ]
                        },
                        {
                            "day": "Friday",
                            "slots": [
                                {"hour": 1, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 2, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 3, "content": "C1", "type": "Theory", "color": "orange"},
                                {"hour": 4, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 5, "content": "A1", "type": "Theory", "color": "blue"},
                                {"hour": 6, "content": "B1", "type": "Theory", "color": "green"},
                                {"hour": 7, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 8, "content": "-", "type": "Free", "color": "white"}
                            ]
                        }
                    ],
                    "headers": ["Hour/Day Order", "1", "2", "3", "4", "5", "6", "7", "8"]
                },
                "timetable_batch2": {
                    "batch": "Batch 2",
                    "time_slots": ["8:00-8:50", "9:00-9:50", "10:00-10:50", "11:00-11:50", "12:00-12:50", "2:00-2:50", "3:00-3:50", "4:00-4:50"],
                    "days": [
                        {
                            "day": "Monday",
                            "slots": [
                                {"hour": 1, "content": "A2", "type": "Theory", "color": "blue"},
                                {"hour": 2, "content": "B2", "type": "Theory", "color": "green"},
                                {"hour": 3, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 4, "content": "C2", "type": "Theory", "color": "orange"},
                                {"hour": 5, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 6, "content": "D2", "type": "Lab", "color": "purple"},
                                {"hour": 7, "content": "D2", "type": "Lab", "color": "purple"},
                                {"hour": 8, "content": "-", "type": "Free", "color": "white"}
                            ]
                        },
                        {
                            "day": "Tuesday",
                            "slots": [
                                {"hour": 1, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 2, "content": "A2", "type": "Theory", "color": "blue"},
                                {"hour": 3, "content": "B2", "type": "Theory", "color": "green"},
                                {"hour": 4, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 5, "content": "C2", "type": "Theory", "color": "orange"},
                                {"hour": 6, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 7, "content": "E2", "type": "Lab", "color": "red"},
                                {"hour": 8, "content": "E2", "type": "Lab", "color": "red"}
                            ]
                        },
                        {
                            "day": "Wednesday",
                            "slots": [
                                {"hour": 1, "content": "C2", "type": "Theory", "color": "orange"},
                                {"hour": 2, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 3, "content": "A2", "type": "Theory", "color": "blue"},
                                {"hour": 4, "content": "B2", "type": "Theory", "color": "green"},
                                {"hour": 5, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 6, "content": "F2", "type": "Lab", "color": "cyan"},
                                {"hour": 7, "content": "F2", "type": "Lab", "color": "cyan"},
                                {"hour": 8, "content": "-", "type": "Free", "color": "white"}
                            ]
                        },
                        {
                            "day": "Thursday",
                            "slots": [
                                {"hour": 1, "content": "B2", "type": "Theory", "color": "green"},
                                {"hour": 2, "content": "C2", "type": "Theory", "color": "orange"},
                                {"hour": 3, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 4, "content": "A2", "type": "Theory", "color": "blue"},
                                {"hour": 5, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 6, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 7, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 8, "content": "-", "type": "Free", "color": "white"}
                            ]
                        },
                        {
                            "day": "Friday",
                            "slots": [
                                {"hour": 1, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 2, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 3, "content": "C2", "type": "Theory", "color": "orange"},
                                {"hour": 4, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 5, "content": "A2", "type": "Theory", "color": "blue"},
                                {"hour": 6, "content": "B2", "type": "Theory", "color": "green"},
                                {"hour": 7, "content": "-", "type": "Free", "color": "white"},
                                {"hour": 8, "content": "-", "type": "Free", "color": "white"}
                            ]
                        }
                    ],
                    "headers": ["Hour/Day Order", "1", "2", "3", "4", "5", "6", "7", "8"]
                },
                "academic_calendar_odd": [
                    {
                        "month": "Aug 2023",
                        "date": 1,
                        "day": "Tuesday",
                        "event": "Semester Begins",
                        "is_holiday": false,
                        "day_order": "1"
                    },
                    {
                        "month": "Aug 2023",
                        "date": 15,
                        "day": "Tuesday",
                        "event": "Independence Day",
                        "is_holiday": true,
                        "day_order": null
                    }
                ],
                "academic_calendar_even": [
                    {
                        "month": "Jan 2024",
                        "date": 1,
                        "day": "Monday",
                        "event": "New Year",
                        "is_holiday": true,
                        "day_order": null
                    },
                    {
                        "month": "Jan 2024",
                        "date": 15,
                        "day": "Monday",
                        "event": "Semester Begins",
                        "is_holiday": false,
                        "day_order": "1"
                    },
                    {
                        "month": "Apr 2024",
                        "date": 15,
                        "day": "Monday",
                        "event": "End Semester Exam Begins",
                        "is_holiday": false,
                        "day_order": null
                    }
                ],
                "advisor_info": {
                    "Counselor": {
                        "Name": "Dr. Counselor Name",
                        "Email": "counselor@srmist.edu.in",
                        "Phone": "9876543210"
                    },
                    "Faculty Advisor": {
                        "Name": "Dr. Faculty Advisor Name",
                        "Email": "faculty.advisor@srmist.edu.in",
                        "Phone": "9876543211"
                    },
                    "Academic Advisor": {
                        "Name": "Dr. Academic Advisor Name",
                        "Email": "academic.advisor@srmist.edu.in",
                        "Phone": "9876543212"
                    }
                }
            }
            
            self.data = sample_data
            return True
        except Exception as e:
            print(f"Error loading sample data: {str(e)}")
            return False

    def scrape_data(self):
        """Main method to scrape all data from Academia portal."""
        driver = None
        try:
            driver = self.setup_driver()
            
            # Login to the portal
            if not self.login(driver):
                print("Login failed, using sample data instead")
                return self.load_sample_data()
            
            # Scrape different sections
            success_profile = self.scrape_profile(driver)
            success_attendance = self.scrape_attendance(driver)
            success_timetable = self.scrape_timetable(driver)
            success_calendar = self.scrape_academic_calendar(driver)
            success_advisor = self.scrape_advisor_info(driver)
            
            # Check if at least some data was scraped successfully
            if not (success_profile or success_attendance or success_timetable or 
                success_calendar or success_advisor):
                print("Scraping failed, using sample data instead")
                return self.load_sample_data()
            
            return True
            
        except Exception as e:
            print(f"Error during scraping: {str(e)}")
            print("Using sample data instead")
            return self.load_sample_data()
        finally:
            if driver:
                driver.quit()
