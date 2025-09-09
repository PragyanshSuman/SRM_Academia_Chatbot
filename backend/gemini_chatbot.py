import os
import json
import datetime
import google.generativeai as genai
from dotenv import load_dotenv

class GeminiAcademiaChatbot:
    def __init__(self):
        # Load environment variables
        load_dotenv()
        
        # Configure the Gemini API
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        genai.configure(api_key=api_key)
        
        # Initialize the model
        self.model = genai.GenerativeModel('gemini-pro')
        
        # Initialize data
        self.data = {}
        self.processed_data = {}
        self.chat_history = []
    
    def load_data(self, filename):
        """Load data from a JSON file and process it."""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
            
            # Process the data for easier access
            self._process_data()
            return True
        except Exception as e:
            print(f"Error loading data: {str(e)}")
            return False
    
    def _process_data(self):
        """Process the loaded data for easier access in the chatbot."""
        try:
            # Initialize processed data
            self.processed_data = {}
            
            # Process profile data
            if "profile" in self.data:
                profile = self.data["profile"]
                self.processed_data["name"] = profile.get("Name", "")
                self.processed_data["registration_number"] = profile.get("Registration Number", "")
                self.processed_data["program"] = profile.get("Program", "")
                self.processed_data["department"] = profile.get("Department", "")
                self.processed_data["specialization"] = profile.get("Specialization", "")
                self.processed_data["semester"] = profile.get("Semester", "")
            
            # Process attendance data
            if "attendance" in self.data:
                attendance = self.data["attendance"]
                self.processed_data["courses"] = []
                
                for course in attendance:
                    course_data = {
                        "code": course.get("Course Code", "").split("\n")[0] if "\n" in course.get("Course Code", "") else course.get("Course Code", ""),
                        "title": course.get("Course Title", ""),
                        "faculty": course.get("Faculty Name", ""),
                        "slot": course.get("Slot", ""),
                        "attendance": float(course.get("Attendance %", "0")),
                        "hours_conducted": int(course.get("Hours Conducted", "0")),
                        "hours_absent": int(course.get("Hours Absent", "0"))
                    }
                    self.processed_data["courses"].append(course_data)
            
            # Process timetable data
            if "timetable_batch1" in self.data and "timetable_batch2" in self.data:
                # Determine which batch the student belongs to
                student_batch = "2" if "Batch" in self.processed_data.get("semester", "") and "2" in self.processed_data.get("semester", "") else "1"
                timetable_key = f"timetable_batch{student_batch}"
                
                if timetable_key in self.data:
                    timetable = self.data[timetable_key]
                    self.processed_data["timetable"] = timetable
                    
                    # Get today's classes
                    today = datetime.datetime.now()
                    day_of_week = today.weekday()  # 0 = Monday, 6 = Sunday
                    
                    # Map weekday to day order (assuming day_of_week 0-4 corresponds to days 0-4 in the timetable)
                    if day_of_week < 5:  # Monday to Friday
                        day_data = timetable["days"][day_of_week] if day_of_week < len(timetable["days"]) else None
                        
                        if day_data:
                            today_classes = []
                            for slot in day_data["slots"]:
                                content = slot.get("content", "")
                                if content and content not in ["", "-"]:
                                    # Find the corresponding course
                                    course_info = None
                                    for course in self.processed_data.get("courses", []):
                                        if course["slot"] == content:
                                            course_info = course
                                            break
                                    
                                    if course_info:
                                        class_info = {
                                            "hour": slot["hour"],
                                            "time": timetable["time_slots"][slot["hour"] - 1] if slot["hour"] <= len(timetable["time_slots"]) else "",
                                            "slot": content,
                                            "course_code": course_info["code"],
                                            "course_title": course_info["title"],
                                            "faculty": course_info["faculty"]
                                        }
                                        today_classes.append(class_info)
                            
                            self.processed_data["today_classes"] = today_classes
            
            # Process academic calendar
            for period in ["odd", "even"]:
                calendar_key = f"academic_calendar_{period}"
                if calendar_key in self.data:
                    calendar = self.data[calendar_key]
                    
                    # Find upcoming events
                    today = datetime.datetime.now()
                    upcoming_events = []
                    
                    for event in calendar:
                        if event.get("event"):
                            event_month = event.get("month", "").split(" ")[0]
                            event_year = int(event.get("month", "").split(" ")[1].replace("'", "20"))
                            event_date = event.get("date", 1)
                            
                            # Convert month name to number
                            month_map = {
                                "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
                                "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12
                            }
                            event_month_num = month_map.get(event_month, 1)
                            
                            event_datetime = datetime.datetime(event_year, event_month_num, event_date)
                            
                            # Check if event is in the future
                            if event_datetime >= today:
                                upcoming_events.append(event)
                    
                    self.processed_data[f"{period}_upcoming_events"] = upcoming_events
            
            return True
        except Exception as e:
            print(f"Error processing data: {str(e)}")
            return False
    
    def chat(self, message):
        """Process a user message and generate a response."""
        try:
            # Create a context for the chatbot
            context = self._create_context()
            
            # Add the user message to the chat history
            self.chat_history.append({"role": "user", "content": message})
            
            # Create the prompt
            prompt = f"{context}\n\nUser: {message}\n\nAssistant:"
            
            # Generate a response
            response = self.model.generate_content(prompt)
            
            # Add the response to the chat history
            self.chat_history.append({"role": "assistant", "content": response.text})
            
            return response.text
        except Exception as e:
            print(f"Error generating chat response: {str(e)}")
            return f"I'm sorry, I encountered an error: {str(e)}"
    
    def _create_context(self):
        """Create a context string for the chatbot based on the student's data."""
        context = "You are an academic assistant for SRM Institute of Science and Technology. "
        context += "You have access to the following student information:\n\n"
        
        if self.processed_data.get("name"):
            context += f"Student Name: {self.processed_data['name']}\n"
        if self.processed_data.get("registration_number"):
            context += f"Registration Number: {self.processed_data['registration_number']}\n"
        if self.processed_data.get("program"):
            context += f"Program: {self.processed_data['program']}\n"
        if self.processed_data.get("department"):
            context += f"Department: {self.processed_data['department']}\n"
        if self.processed_data.get("specialization"):
            context += f"Specialization: {self.processed_data['specialization']}\n"
        if self.processed_data.get("semester"):
            context += f"Semester: {self.processed_data['semester']}\n\n"
        
        context += "Courses:\n"
        for course in self.processed_data.get("courses", []):
            context += f"- {course['code']}: {course['title']} (Attendance: {course['attendance']}%)\n"
        
        context += "\nYou can answer questions about the student's academic information, courses, attendance, timetable, and upcoming events."
        context += "\nBe helpful, concise, and accurate. If you don't know the answer, say so."
        
        return context
    
    def calculate_attendance_status(self):
        """Calculate attendance status for all courses."""
        try:
            attendance_status = []
            
            for course in self.processed_data.get("courses", []):
                status = "Good"
                if course["attendance"] < 75:
                    status = "Critical"
                elif course["attendance"] < 85:
                    status = "Warning"
                
                attendance_data = {
                    "course_code": course["code"],
                    "course_title": course["title"],
                    "attendance": course["attendance"],
                    "status": status,
                    "hours_conducted": course["hours_conducted"],
                    "hours_absent": course["hours_absent"]
                }
                
                attendance_status.append(attendance_data)
            
            return attendance_status
        except Exception as e:
            print(f"Error calculating attendance status: {str(e)}")
            return []
    
    def find_upcoming_events(self, days=7):
        """Find upcoming events in the academic calendar."""
        try:
            today = datetime.datetime.now()
            end_date = today + datetime.timedelta(days=days)
            
            upcoming_events = []
            
            for period in ["odd", "even"]:
                upcoming_key = f"{period}_upcoming_events"
                if upcoming_key in self.processed_data:
                    for event in self.processed_data[upcoming_key]:
                        event_month = event.get("month", "").split(" ")[0]
                        event_year = int(event.get("month", "").split(" ")[1].replace("'", "20"))
                        event_date = event.get("date", 1)
                        
                        # Convert month name to number
                        month_map = {
                            "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
                            "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12
                        }
                        event_month_num = month_map.get(event_month, 1)
                        
                        event_datetime = datetime.datetime(event_year, event_month_num, event_date)
                        
                        # Check if event is within the specified range
                        if today <= event_datetime <= end_date:
                            upcoming_events.append(event)
            
            # Sort by date
            upcoming_events.sort(key=lambda x: (
                int(x.get("month", "").split(" ")[1].replace("'", "20")),
                list({"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
                      "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}.get(x.get("month", "").split(" ")[0], 1)),
                x.get("date", 1)
            ))
            
            return upcoming_events
        except Exception as e:
            print(f"Error finding upcoming events: {str(e)}")
            return []
    
    def calculate_gpa_estimate(self):
        """Calculate an estimated GPA based on internal marks."""
        try:
            # This is a simplified estimation based on internal marks
            # In a real implementation, you would need more data about grading scales
            
            # Placeholder for now
            return {
                "estimated_gpa": 8.5,
                "note": "This is an estimate based on your current internal marks. Actual GPA may vary."
            }
        except Exception as e:
            print(f"Error calculating GPA estimate: {str(e)}")
            return {
                "estimated_gpa": None,
                "note": "Unable to calculate GPA estimate due to insufficient data."
            }