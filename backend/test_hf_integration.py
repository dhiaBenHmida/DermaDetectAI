#!/usr/bin/env python3
"""
Test script to verify Hugging Face integration for DermaDetectAISkinAI

This script tests:
1. Loading MedGemma model from Hugging Face Hub
2. Loading derm-foundation model from Hugging Face Hub
3. Authentication with HF token
4. Fallback mechanism when local models are not available

Run this script to test the integration before deploying to DigitalOcean.
"""

import os
import sys
import logging
from PIL import Image
import io
import base64

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def test_config():
    """Test that configuration values are properly set."""
    print("=" * 60)
    print("TESTING CONFIGURATION")
    print("=" * 60)
    
    try:
        from config import HF_TOKEN, HF_MEDGEMMA_MODEL_ID, HF_DERM_MODEL_ID
        
        print(f"✅ HF Token configured: {'Yes' if HF_TOKEN else 'No'}")
        print(f"✅ MedGemma Model ID: {HF_MEDGEMMA_MODEL_ID}")
        print(f"✅ Derm Foundation Model ID: {HF_DERM_MODEL_ID}")
        
        if not HF_TOKEN:
            print("⚠️  WARNING: No HF token configured - public models only")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def test_foundation_model():
    """Test loading the derm-foundation model from Hugging Face."""
    print("\n" + "=" * 60)
    print("TESTING DERM-FOUNDATION MODEL")
    print("=" * 60)
    
    try:
        from ml_models import load_foundation_model_from_hf, is_foundation_model_loaded
        
        print("📥 Attempting to load derm-foundation model from Hugging Face...")
        
        # Try to load the model
        model = load_foundation_model_from_hf(force_reload=True)
        
        if model is not None:
            print("✅ Derm-foundation model loaded successfully!")
            print(f"   Model type: {type(model)}")
            
            # Test if check function works
            loaded = is_foundation_model_loaded()
            print(f"✅ Model check function works: {loaded}")
            
            return True
        else:
            print("❌ Failed to load derm-foundation model")
            return False
            
    except Exception as e:
        print(f"❌ Derm-foundation model test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_medgemma_model():
    """Test loading the MedGemma model from Hugging Face."""
    print("\n" + "=" * 60)
    print("TESTING MEDGEMMA MODEL")
    print("=" * 60)
    
    try:
        from medgemma_pipeline import load_medgemma_model, is_medgemma_loaded, get_medgemma_pipe
        
        print("📥 Attempting to load MedGemma model from Hugging Face...")
        
        # Force loading from HF by using non-existent local directory
        load_medgemma_model("non_existent_directory")
        
        # Check if model is loaded
        if is_medgemma_loaded():
            print("✅ MedGemma model loaded successfully!")
            
            # Test getting the pipeline
            pipe = get_medgemma_pipe()
            if pipe is not None:
                print(f"✅ Pipeline accessible: {type(pipe)}")
                print(f"   Model name: {pipe.model.config.name_or_path if hasattr(pipe, 'model') else 'Unknown'}")
                return True
            else:
                print("❌ Pipeline not accessible")
                return False
        else:
            print("❌ MedGemma model not loaded")
            return False
            
    except Exception as e:
        print(f"❌ MedGemma model test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_model_inference():
    """Test basic inference with loaded models."""
    print("\n" + "=" * 60)
    print("TESTING MODEL INFERENCE")
    print("=" * 60)
    
    try:
        # Create a simple test image (1x1 transparent PNG)
        test_image_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
        test_image_bytes = base64.b64decode(test_image_b64)
        test_image = Image.open(io.BytesIO(test_image_bytes))
        
        print("🧪 Testing foundation model inference...")
        from ml_models import get_foundation_model_embedding
        
        embedding = get_foundation_model_embedding(test_image_bytes)
        if embedding is not None:
            print(f"✅ Foundation model inference successful! Embedding shape: {embedding.shape if hasattr(embedding, 'shape') else 'Unknown'}")
        else:
            print("⚠️  Foundation model inference returned None")
        
        print("\n🧪 Testing MedGemma inference...")
        from medgemma_pipeline import run_medgemma_analysis
        import asyncio
        
        async def test_medgemma_inference():
            context = {
                'differential_diagnoses': 'Test condition',
                'confidence_scores': {'test': '50%'},
                'top_candidate': 'test'
            }
            
            result = await run_medgemma_analysis(test_image, 'diagnosis', context)
            if result and 'error' not in result:
                print("✅ MedGemma inference successful!")
                print(f"   Result keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
                return True
            else:
                print(f"⚠️  MedGemma inference returned error or None: {result}")
                return False
        
        # Run the async test
        result = asyncio.run(test_medgemma_inference())
        return result
        
    except Exception as e:
        print(f"❌ Model inference test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("🚀 Starting DermaDetectAISkinAI Hugging Face Integration Tests")
    print("🌟 Testing Big Daddy's enhanced pipeline with HF fallback support")
    
    all_tests_passed = True
    
    # Test 1: Configuration
    if not test_config():
        all_tests_passed = False
    
    # Test 2: Foundation Model
    if not test_foundation_model():
        all_tests_passed = False
    
    # Test 3: MedGemma Model  
    if not test_medgemma_model():
        all_tests_passed = False
    
    # Test 4: Inference
    if not test_model_inference():
        all_tests_passed = False
        
    # Final Results
    print("\n" + "=" * 60)
    print("TEST RESULTS")
    print("=" * 60)
    
    if all_tests_passed:
        print("🎉 ALL TESTS PASSED!")
        print("✅ Your pipeline is ready for DigitalOcean deployment")
        print("✅ Both local and Hugging Face models are supported")
        return 0
    else:
        print("❌ SOME TESTS FAILED!")
        print("⚠️  Please check the errors above before deploying")
        return 1

if __name__ == "__main__":
    sys.exit(main()) 