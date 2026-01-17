import requests
import sys
import json
from datetime import datetime

class TherapySkillsAPITester:
    def __init__(self, base_url="https://skills-game.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
        
        result = {
            "test": name,
            "success": success,
            "details": details
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {name}")
        if details:
            print(f"    {details}")

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        if headers is None:
            headers = {'Content-Type': 'application/json'}

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)

            success = response.status_code == expected_status
            details = f"Status: {response.status_code}"
            
            if success:
                try:
                    response_data = response.json()
                    details += f", Response: {json.dumps(response_data, indent=2)[:200]}..."
                except:
                    details += f", Response: {response.text[:100]}..."
            else:
                details += f", Expected: {expected_status}"
                try:
                    error_data = response.json()
                    details += f", Error: {error_data}"
                except:
                    details += f", Error: {response.text[:100]}"

            self.log_test(name, success, details)
            return success, response.json() if success else {}

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_api_root(self):
        """Test API root endpoint"""
        return self.run_test("API Root", "GET", "", 200)

    def test_get_questions(self):
        """Test getting quiz questions"""
        success, response = self.run_test("Get Questions", "GET", "questions", 200)
        if success:
            questions = response
            if len(questions) == 10:
                self.log_test("Questions Count", True, f"Found {len(questions)} questions")
            else:
                self.log_test("Questions Count", False, f"Expected 10 questions, got {len(questions)}")
            
            # Check question structure
            if questions and 'question' in questions[0] and 'options' in questions[0]:
                self.log_test("Question Structure", True, "Questions have required fields")
            else:
                self.log_test("Question Structure", False, "Questions missing required fields")
        
        return success

    def test_get_questions_with_answers(self):
        """Test getting quiz questions with answers"""
        return self.run_test("Get Questions with Answers", "GET", "questions/with-answers", 200)

    def test_create_player_valid(self):
        """Test creating a valid player"""
        timestamp = datetime.now().strftime("%H%M%S")
        test_email = f"test{timestamp}@example.com"
        test_alias = f"TestUser{timestamp}"
        
        success, response = self.run_test(
            "Create Valid Player",
            "POST",
            "players",
            200,
            data={"email": test_email, "alias": test_alias}
        )
        
        if success:
            # Store for later tests
            self.test_email = test_email
            self.test_alias = test_alias
            self.test_player_id = response.get('id')
            
            # Validate response structure
            required_fields = ['id', 'email', 'alias', 'created_at']
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                self.log_test("Player Response Structure", True, "All required fields present")
            else:
                self.log_test("Player Response Structure", False, f"Missing fields: {missing_fields}")
        
        return success

    def test_create_player_invalid_email(self):
        """Test creating player with invalid email"""
        return self.run_test(
            "Create Player - Invalid Email",
            "POST",
            "players",
            422,  # Validation error
            data={"email": "invalid-email", "alias": "TestUser"}
        )

    def test_create_player_invalid_alias(self):
        """Test creating player with invalid alias (too short)"""
        return self.run_test(
            "Create Player - Invalid Alias (Short)",
            "POST",
            "players",
            422,  # Validation error
            data={"email": "test@example.com", "alias": "ab"}
        )

    def test_create_player_invalid_alias_long(self):
        """Test creating player with invalid alias (too long)"""
        return self.run_test(
            "Create Player - Invalid Alias (Long)",
            "POST",
            "players",
            422,  # Validation error
            data={"email": "test@example.com", "alias": "a" * 25}
        )

    def test_duplicate_player(self):
        """Test creating duplicate player"""
        if not hasattr(self, 'test_email'):
            self.log_test("Duplicate Player Test", False, "No test email available")
            return False
            
        return self.run_test(
            "Create Duplicate Player",
            "POST",
            "players",
            400,  # Bad request for duplicate
            data={"email": self.test_email, "alias": "AnotherAlias"}
        )

    def test_check_player_exists(self):
        """Test checking if player exists"""
        if not hasattr(self, 'test_email'):
            self.log_test("Check Player Exists", False, "No test email available")
            return False
            
        success, response = self.run_test(
            "Check Player Exists",
            "GET",
            f"players/check/{self.test_email}",
            200
        )
        
        if success and response.get('exists') == True:
            self.log_test("Player Exists Check", True, "Player correctly identified as existing")
        elif success:
            self.log_test("Player Exists Check", False, f"Expected exists=True, got {response}")
        
        return success

    def test_check_player_not_exists(self):
        """Test checking non-existent player"""
        fake_email = f"nonexistent{datetime.now().strftime('%H%M%S')}@example.com"
        success, response = self.run_test(
            "Check Player Not Exists",
            "GET",
            f"players/check/{fake_email}",
            200
        )
        
        if success and response.get('exists') == False:
            self.log_test("Player Not Exists Check", True, "Non-existent player correctly identified")
        elif success:
            self.log_test("Player Not Exists Check", False, f"Expected exists=False, got {response}")
        
        return success

    def test_complete_game(self):
        """Test completing a game"""
        if not hasattr(self, 'test_email'):
            self.log_test("Complete Game", False, "No test email available")
            return False
            
        test_time = 45000  # 45 seconds in milliseconds
        
        success, response = self.run_test(
            "Complete Game",
            "POST",
            f"players/{self.test_email}/complete",
            200,
            data={"time_ms": test_time}
        )
        
        if success and response.get('time_ms') == test_time:
            self.log_test("Game Completion Time", True, f"Time correctly saved: {test_time}ms")
        elif success:
            self.log_test("Game Completion Time", False, f"Expected time {test_time}, got {response.get('time_ms')}")
        
        return success

    def test_complete_game_already_completed(self):
        """Test completing game that's already completed"""
        if not hasattr(self, 'test_email'):
            self.log_test("Complete Game Already Done", False, "No test email available")
            return False
            
        return self.run_test(
            "Complete Game Already Done",
            "POST",
            f"players/{self.test_email}/complete",
            400,  # Should fail for already completed game
            data={"time_ms": 50000}
        )

    def test_get_leaderboard(self):
        """Test getting leaderboard"""
        success, response = self.run_test("Get Leaderboard", "GET", "leaderboard", 200)
        
        if success:
            # Check leaderboard structure
            required_fields = ['top_10', 'total_players']
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                self.log_test("Leaderboard Structure", True, "All required fields present")
            else:
                self.log_test("Leaderboard Structure", False, f"Missing fields: {missing_fields}")
            
            # Check if our test player appears
            if hasattr(self, 'test_email'):
                player_success, player_response = self.run_test(
                    "Get Leaderboard with Player",
                    "GET",
                    f"leaderboard?email={self.test_email}",
                    200
                )
                
                if player_success and player_response.get('player_rank'):
                    self.log_test("Player Rank in Leaderboard", True, f"Player rank: {player_response.get('player_rank')}")
                elif player_success:
                    self.log_test("Player Rank in Leaderboard", False, "Player not found in leaderboard")
        
        return success

    def run_all_tests(self):
        """Run all API tests"""
        print("🧪 Starting Therapy Skills Challenge API Tests")
        print("=" * 50)
        
        # Basic API tests
        self.test_api_root()
        self.test_get_questions()
        self.test_get_questions_with_answers()
        
        # Player creation tests
        self.test_create_player_valid()
        self.test_create_player_invalid_email()
        self.test_create_player_invalid_alias()
        self.test_create_player_invalid_alias_long()
        self.test_duplicate_player()
        
        # Player checking tests
        self.test_check_player_exists()
        self.test_check_player_not_exists()
        
        # Game completion tests
        self.test_complete_game()
        self.test_complete_game_already_completed()
        
        # Leaderboard tests
        self.test_get_leaderboard()
        
        # Print summary
        print("\n" + "=" * 50)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print("❌ Some tests failed!")
            failed_tests = [test for test in self.test_results if not test['success']]
            print("\nFailed tests:")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['details']}")
            return 1

def main():
    tester = TherapySkillsAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())