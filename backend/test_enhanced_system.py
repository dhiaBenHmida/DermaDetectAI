#!/usr/bin/env python3
"""
Comprehensive test suite for the Enhanced Question Flow System
Tests all components: validation, crucial questions, batch generation, caching, and performance
"""

import asyncio
import time
import json
from datetime import datetime
from typing import Dict, List, Any

# Import our enhanced system
from enhanced_question_flow import (
    get_enhanced_question_batch_v2,
    CrucialQuestions, 
    ValidationQuestionGenerator,
    AdvancedQuestionCache,
    EnhancedFlowManager,
    BatchMedGemmaGenerator,
    _global_advanced_cache
)

class EnhancedSystemTester:
    """Comprehensive test suite for the enhanced question system"""
    
    def __init__(self):
        self.test_results = {
            "tests_run": 0,
            "tests_passed": 0,
            "tests_failed": 0,
            "performance_metrics": {},
            "errors": []
        }
    
    async def run_all_tests(self):
        """Run comprehensive test suite"""
        
        print("🧪 Starting Enhanced Question System Test Suite")
        print("=" * 60)
        
        # Test 1: Crucial Questions
        await self._test_crucial_questions()
        
        # Test 2: Validation Questions
        await self._test_validation_questions()
        
        # Test 3: Batch Generation
        await self._test_batch_generation()
        
        # Test 4: Caching System
        await self._test_caching_system()
        
        # Test 5: Performance Benchmarks
        await self._test_performance()
        
        # Test 6: Error Handling
        await self._test_error_handling()
        
        # Test 7: End-to-End Flow
        await self._test_end_to_end_flow()
        
        # Print final results
        self._print_test_summary()
    
    async def _test_crucial_questions(self):
        """Test crucial medical questions functionality"""
        
        print("\n🏥 Testing Crucial Medical Questions...")
        
        try:
            crucial_questions = CrucialQuestions.get_all_crucial()
            
            # Verify structure
            assert len(crucial_questions) >= 5, f"Expected at least 5 crucial questions, got {len(crucial_questions)}"
            
            # Verify required fields
            required_fields = ["question_id", "question_text", "options", "rationale", "is_crucial"]
            for question in crucial_questions:
                for field in required_fields:
                    assert field in question, f"Missing field '{field}' in question {question.get('question_id', 'unknown')}"
            
            # Verify priorities
            age_question = next((q for q in crucial_questions if q["question_id"] == "age_range"), None)
            assert age_question is not None, "Age question not found"
            assert age_question.get("priority", 999) <= 2, "Age question should have high priority"
            
            drug_allergy_question = next((q for q in crucial_questions if q["question_id"] == "drug_allergies"), None)
            assert drug_allergy_question is not None, "Drug allergy question not found"
            assert drug_allergy_question.get("is_mandatory", False), "Drug allergy question should be mandatory"
            
            self._record_test("Crucial Questions", True, "All crucial questions properly structured")
            
        except Exception as e:
            self._record_test("Crucial Questions", False, str(e))
    
    async def _test_validation_questions(self):
        """Test validation question generation"""
        
        print("\n✅ Testing Validation Questions...")
        
        try:
            # Test with different confidence levels
            test_cases = [
                ("Acne vulgaris", 0.9, "high"),
                ("Dermatitis", 0.7, "moderate"), 
                ("Rosacea", 0.5, "preliminary")
            ]
            
            for diagnosis, confidence, expected_confidence in test_cases:
                generator = ValidationQuestionGenerator(diagnosis, confidence)
                validation_q = generator.get_validation_question()
                
                # Verify structure
                assert validation_q["question_id"] == "ai_diagnosis_validation"
                assert diagnosis in validation_q["question_text"]
                assert expected_confidence in validation_q["question_text"]
                assert len(validation_q["options"]) >= 4
                assert validation_q.get("is_validation", False)
                assert validation_q.get("allow_other_option", False)
            
            self._record_test("Validation Questions", True, "All validation questions generated correctly")
            
        except Exception as e:
            self._record_test("Validation Questions", False, str(e))
    
    async def _test_batch_generation(self):
        """Test batch question generation"""
        
        print("\n🚀 Testing Batch Generation...")
        
        try:
            diagnosis = "Acne vulgaris"
            confidence = 0.85
            
            # Test initial validation batch
            answered_questions = {}
            batch = await get_enhanced_question_batch_v2(diagnosis, confidence, answered_questions)
            
            assert len(batch.questions) >= 2, f"Expected at least 2 questions in validation batch, got {len(batch.questions)}"
            assert batch.batch_type in ["validation_crucial", "validation"], f"Unexpected batch type: {batch.batch_type}"
            assert batch.reasoning is not None and len(batch.reasoning) > 0
            
            # Verify validation question is first
            first_question = batch.questions[0]
            assert first_question.get("is_validation", False), "First question should be validation question"
            
            # Test follow-up batch
            answered_questions = {
                "ai_diagnosis_validation": "Yes, this matches exactly what I'm seeing",
                "age_range": "25-45",
                "drug_allergies": "No known drug allergies"
            }
            
            batch = await get_enhanced_question_batch_v2(diagnosis, confidence, answered_questions, "Yes, this matches exactly what I'm seeing")
            
            assert len(batch.questions) >= 1, f"Expected at least 1 question in follow-up batch, got {len(batch.questions)}"
            assert batch.batch_type in ["context_follow_up", "follow_up"], f"Unexpected batch type: {batch.batch_type}"
            
            self._record_test("Batch Generation", True, "Batch generation working correctly")
            
        except Exception as e:
            self._record_test("Batch Generation", False, str(e))
    
    async def _test_caching_system(self):
        """Test advanced caching system"""
        
        print("\n💾 Testing Caching System...")
        
        try:
            cache = AdvancedQuestionCache()
            
            # Test crucial questions caching
            crucial_1 = cache.get_crucial_questions()
            crucial_2 = cache.get_crucial_questions()
            
            assert crucial_1 == crucial_2, "Crucial questions should be identical from cache"
            
            # Test cache stats
            stats = cache.get_cache_stats()
            assert "cache_hits" in stats
            assert "cache_misses" in stats
            assert "hit_rate_percent" in stats
            assert stats["cache_hits"] >= 2, "Should have at least 2 cache hits"
            
            # Test context question caching
            async def dummy_generator():
                return [{"question_id": "test", "question_text": "Test question", "options": ["A", "B"], "rationale": "Test"}]
            
            questions_1 = await cache.get_context_questions("test_key", dummy_generator)
            questions_2 = await cache.get_context_questions("test_key", dummy_generator)
            
            assert questions_1 == questions_2, "Context questions should be identical from cache"
            
            # Verify cache hit was recorded
            new_stats = cache.get_cache_stats()
            assert new_stats["cache_hits"] > stats["cache_hits"], "Cache hit should be recorded"
            
            self._record_test("Caching System", True, "Caching system working correctly")
            
        except Exception as e:
            self._record_test("Caching System", False, str(e))
    
    async def _test_performance(self):
        """Test performance benchmarks"""
        
        print("\n⚡ Testing Performance...")
        
        try:
            diagnosis = "Acne vulgaris"
            confidence = 0.85
            test_count = 5
            
            # Benchmark batch generation
            start_time = time.time()
            
            for i in range(test_count):
                answered_questions = {"test_q_" + str(i): "test_answer"}
                batch = await get_enhanced_question_batch_v2(diagnosis, confidence, answered_questions)
                assert len(batch.questions) > 0
            
            total_time = time.time() - start_time
            avg_time = total_time / test_count
            
            # Performance assertions
            assert avg_time < 2.0, f"Average generation time {avg_time:.2f}s exceeds 2s limit"
            
            # Test cache performance
            cache_stats = _global_advanced_cache.get_cache_stats()
            hit_rate = cache_stats.get("hit_rate_percent", 0)
            
            self.test_results["performance_metrics"] = {
                "avg_generation_time": round(avg_time, 3),
                "total_test_time": round(total_time, 3),
                "cache_hit_rate": hit_rate
            }
            
            self._record_test("Performance", True, f"Performance acceptable: {avg_time:.2f}s avg, {hit_rate:.1f}% cache hit rate")
            
        except Exception as e:
            self._record_test("Performance", False, str(e))
    
    async def _test_error_handling(self):
        """Test error handling and fallbacks"""
        
        print("\n🛡️ Testing Error Handling...")
        
        try:
            # Test with invalid inputs
            batch = await get_enhanced_question_batch_v2("", 0.0, {})
            assert len(batch.questions) > 0, "Should generate fallback questions even with invalid input"
            
            # Test with extreme confidence values
            batch = await get_enhanced_question_batch_v2("Test Condition", 1.5, {})  # Invalid confidence > 1.0
            assert len(batch.questions) > 0, "Should handle invalid confidence gracefully"
            
            batch = await get_enhanced_question_batch_v2("Test Condition", -0.5, {})  # Invalid confidence < 0.0
            assert len(batch.questions) > 0, "Should handle negative confidence gracefully"
            
            self._record_test("Error Handling", True, "Error handling working correctly")
            
        except Exception as e:
            self._record_test("Error Handling", False, str(e))
    
    async def _test_end_to_end_flow(self):
        """Test complete end-to-end question flow"""
        
        print("\n🎯 Testing End-to-End Flow...")
        
        try:
            diagnosis = "Acne vulgaris"
            confidence = 0.85
            conversation_flow = []
            
            # Step 1: Initial validation batch
            answered_questions = {}
            batch = await get_enhanced_question_batch_v2(diagnosis, confidence, answered_questions)
            conversation_flow.append(f"Initial batch: {len(batch.questions)} questions ({batch.batch_type})")
            
            # Step 2: Answer validation and get follow-up
            answered_questions["ai_diagnosis_validation"] = "Yes, this matches exactly what I'm seeing"
            answered_questions["age_range"] = "25-45"
            answered_questions["drug_allergies"] = "No known drug allergies"
            
            batch = await get_enhanced_question_batch_v2(diagnosis, confidence, answered_questions, "Yes, this matches exactly what I'm seeing")
            conversation_flow.append(f"Follow-up batch: {len(batch.questions)} questions ({batch.batch_type})")
            
            # Step 3: Continue until completion
            max_iterations = 3
            for i in range(max_iterations):
                if batch.is_final_batch:
                    break
                
                # Simulate answering more questions
                for q in batch.questions:
                    if q["question_id"] not in answered_questions:
                        answered_questions[q["question_id"]] = q["options"][0] if q["options"] else "test_answer"
                
                batch = await get_enhanced_question_batch_v2(diagnosis, confidence, answered_questions, "Yes, this matches exactly what I'm seeing")
                conversation_flow.append(f"Iteration {i+1}: {len(batch.questions)} questions ({batch.batch_type})")
            
            # Verify flow completed reasonably
            assert len(conversation_flow) >= 2, "Should have at least validation and follow-up batches"
            assert len(answered_questions) >= 3, f"Should have answered at least 3 questions, got {len(answered_questions)}"
            
            self._record_test("End-to-End Flow", True, f"Complete flow: {' -> '.join(conversation_flow)}")
            
        except Exception as e:
            self._record_test("End-to-End Flow", False, str(e))
    
    def _record_test(self, test_name: str, passed: bool, details: str):
        """Record test result"""
        
        self.test_results["tests_run"] += 1
        
        if passed:
            self.test_results["tests_passed"] += 1
            print(f"  ✅ {test_name}: PASSED - {details}")
        else:
            self.test_results["tests_failed"] += 1
            self.test_results["errors"].append(f"{test_name}: {details}")
            print(f"  ❌ {test_name}: FAILED - {details}")
    
    def _print_test_summary(self):
        """Print comprehensive test summary"""
        
        print("\n" + "=" * 60)
        print("🎯 ENHANCED QUESTION SYSTEM TEST RESULTS")
        print("=" * 60)
        
        results = self.test_results
        success_rate = (results["tests_passed"] / results["tests_run"] * 100) if results["tests_run"] > 0 else 0
        
        print(f"Tests Run: {results['tests_run']}")
        print(f"Tests Passed: {results['tests_passed']}")
        print(f"Tests Failed: {results['tests_failed']}")
        print(f"Success Rate: {success_rate:.1f}%")
        
        if results["performance_metrics"]:
            print(f"\n📊 Performance Metrics:")
            for metric, value in results["performance_metrics"].items():
                print(f"  {metric}: {value}")
        
        if results["errors"]:
            print(f"\n❌ Errors:")
            for error in results["errors"]:
                print(f"  - {error}")
        
        # Print cache statistics
        cache_stats = _global_advanced_cache.get_cache_stats()
        print(f"\n💾 Cache Statistics:")
        for stat, value in cache_stats.items():
            print(f"  {stat}: {value}")
        
        # Overall assessment
        if success_rate >= 85:
            print(f"\n🚀 SYSTEM STATUS: EXCELLENT - Ready for production!")
        elif success_rate >= 70:
            print(f"\n✅ SYSTEM STATUS: GOOD - Minor issues to address")
        else:
            print(f"\n⚠️ SYSTEM STATUS: NEEDS WORK - Multiple issues found")
        
        print("=" * 60)

async def main():
    """Run the enhanced system test suite"""
    
    print("🔬 Enhanced Question Flow System - Comprehensive Test Suite")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    tester = EnhancedSystemTester()
    await tester.run_all_tests()
    
    print(f"\nCompleted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    asyncio.run(main()) 