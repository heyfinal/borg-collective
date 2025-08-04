#!/usr/bin/env python3
"""
BORG AI Router - Intelligent AI Model Selection with Memory Integration
Routes between Claude Code, Claude API, OpenAI, and local Ollama with learning
"""

import os
import json
import subprocess
import logging
import time
import hashlib
from datetime import datetime
from typing import Dict, Any, Optional, Tuple, List
from pathlib import Path

# Import BORG memory system
from borg_memory_core import BorgMemoryManager

class BorgAIRouter:
    """Intelligent AI router with memory-based learning"""
    
    def __init__(self, memory_db_path: str = "~/.local/share/borg/memory.db"):
        self.memory = BorgMemoryManager(memory_db_path)
        self.logger = self._setup_logging()
        
        # Cost tracking per session
        self.session_costs = {
            "claude_code": 0.0,
            "claude_api": 0.0,
            "openai": 0.0,
            "ollama": 0.0
        }
        
        # AI model configurations
        self.ai_configs = {
            "claude_code": {
                "command": ["claude"],
                "cost_per_token": 0.000001,  # Very rough estimate
                "strengths": ["coding", "implementation", "debugging", "analysis"],
                "max_context": 200000,
                "timeout": 300
            },
            "claude_api": {
                "model": "claude-3-5-sonnet-20241022",
                "cost_input": 0.003,  # per 1K tokens
                "cost_output": 0.015,  # per 1K tokens
                "strengths": ["research", "analysis", "complex reasoning", "writing"],
                "max_context": 200000,
                "timeout": 300
            },
            "openai": {
                "model": "gpt-4",
                "cost_input": 0.03,   # per 1K tokens
                "cost_output": 0.06,  # per 1K tokens
                "strengths": ["general", "conversation", "quick tasks"],
                "max_context": 8000,
                "timeout": 180
            },
            "ollama": {
                "model": "llama3.1:8b",
                "cost_input": 0.0,    # Local model, free
                "cost_output": 0.0,   # Local model, free
                "strengths": ["simple", "privacy", "offline"],
                "max_context": 32000,
                "timeout": 60
            }
        }
        
        # Remember AI configurations in memory
        self.memory.remember("ai_configs", "models", self.ai_configs, importance=10)
        
    def _setup_logging(self):
        """Setup logging for AI router"""
        logger = logging.getLogger("BorgAIRouter")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('[%(asctime)s] %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def route_request(self, prompt: str, context: str = "", 
                     force_model: str = None, user_preferences: Dict[str, Any] = None) -> Tuple[str, str, float, Dict[str, Any]]:
        """Route request to optimal AI with memory integration"""
        start_time = time.time()
        
        # Enhance context with memory
        enhanced_context = self._build_context(prompt, context)
        
        # Determine optimal AI model
        if force_model and force_model in self.ai_configs:
            selected_model = force_model
            self.logger.info(f"🎯 Forced model selection: {selected_model}")
        else:
            selected_model = self._select_optimal_ai(prompt, enhanced_context, user_preferences)
            self.logger.info(f"🧠 Intelligent model selection: {selected_model}")
        
        # Execute with selected AI
        try:
            response, cost, metadata = self._execute_with_ai(selected_model, prompt, enhanced_context)
            execution_time = time.time() - start_time
            
            # Learn from this interaction
            self._learn_from_interaction(prompt, selected_model, True, cost, execution_time, metadata)
            
            # Log to memory
            self.memory.log_ai_interaction(
                user_input=prompt,
                ai_response=response,
                ai_model=selected_model,
                cost=cost,
                execution_time=execution_time,
                success=True,
                metadata=metadata
            )
            
            # Update session costs
            self.session_costs[selected_model] += cost
            
            return response, selected_model, cost, {
                "execution_time": execution_time,
                "context_used": len(enhanced_context),
                "metadata": metadata
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"AI routing error with {selected_model}: {str(e)}"
            self.logger.error(error_msg)
            
            # Learn from failure
            self._learn_from_interaction(prompt, selected_model, False, 0.0, execution_time, {"error": str(e)})
            
            # Try fallback model
            fallback_model = self._get_fallback_model(selected_model)
            if fallback_model and fallback_model != selected_model:
                self.logger.info(f"🔄 Trying fallback model: {fallback_model}")
                try:
                    response, cost, metadata = self._execute_with_ai(fallback_model, prompt, enhanced_context)
                    execution_time = time.time() - start_time
                    
                    self.memory.log_ai_interaction(
                        user_input=prompt,
                        ai_response=response,
                        ai_model=fallback_model,
                        cost=cost,
                        execution_time=execution_time,
                        success=True,
                        metadata={**metadata, "fallback_from": selected_model}
                    )
                    
                    self.session_costs[fallback_model] += cost
                    
                    return response, fallback_model, cost, {
                        "execution_time": execution_time,
                        "fallback_used": True,
                        "original_model": selected_model,
                        "metadata": metadata
                    }
                    
                except Exception as fallback_error:
                    error_msg = f"Fallback also failed: {str(fallback_error)}"
                    self.logger.error(error_msg)
            
            return error_msg, selected_model, 0.0, {"error": True, "execution_time": execution_time}
    
    def _build_context(self, prompt: str, base_context: str) -> str:
        """Build enhanced context using memory"""
        context_parts = [base_context] if base_context else []
        
        # Add relevant memories
        memory_results = self.memory.search_memory(prompt[:50])  # Search first 50 chars
        
        if memory_results:
            context_parts.append("\n--- Relevant Previous Knowledge ---")
            for result in memory_results[:3]:  # Top 3 results
                if "content" in result:
                    context_parts.append(f"Topic: {result.get('topic', 'Unknown')}")
                    context_parts.append(f"Content: {result['content'][:200]}...")
                elif "value" in result:
                    context_parts.append(f"Memory: {result['key']} = {str(result['value'])[:100]}")
        
        # Add user preferences
        ai_preference = self.memory.recall("preferences", "preferred_ai_model")
        if ai_preference:
            context_parts.append(f"\n--- User AI Preference ---\nPreferred model: {ai_preference}")
        
        return "\n".join(context_parts)
    
    def _select_optimal_ai(self, prompt: str, context: str, user_preferences: Dict[str, Any] = None) -> str:
        """Select optimal AI using learned patterns and analysis"""
        
        # Analyze prompt characteristics
        prompt_analysis = self._analyze_prompt(prompt)
        
        # Check learned patterns
        learned_model = self.memory.backend.get_best_ai_for_pattern(
            prompt_analysis["type"], 
            prompt_analysis
        )
        
        if learned_model and learned_model in self.ai_configs:
            self.logger.info(f"📚 Using learned pattern: {learned_model}")
            return learned_model
        
        # Rule-based selection with memory-informed scoring
        scores = {}
        
        for model_name, config in self.ai_configs.items():
            score = 0.0
            
            # Base score from model strengths
            for strength in config["strengths"]:
                if strength in prompt.lower():
                    score += 10.0
            
            # Prompt type matching
            if prompt_analysis["type"] == "coding" and "coding" in config["strengths"]:
                score += 20.0
            elif prompt_analysis["type"] == "research" and "research" in config["strengths"]:
                score += 15.0
            elif prompt_analysis["type"] == "simple" and "simple" in config["strengths"]:
                score += 12.0
            
            # Cost consideration (favor cheaper models for simple tasks)
            if prompt_analysis["complexity"] == "simple":
                cost_factor = config.get("cost_input", 0.01)
                score += (0.1 - cost_factor) * 100  # Favor cheaper models
            
            # Context length consideration
            context_length = len(prompt) + len(context)
            if context_length > config.get("max_context", 8000):
                score -= 50.0  # Heavy penalty for exceeding context
            
            # User preferences
            if user_preferences:
                pref_model = user_preferences.get("preferred_ai")
                if pref_model == model_name:
                    score += 15.0
            
            # Historical success rate (from memory)
            stats = self.memory.get_stats()
            model_stats = stats.get("ai_model_usage", {}).get(model_name, {})
            success_rate = model_stats.get("success_rate", 0.5)
            score += success_rate * 10.0
            
            scores[model_name] = score
        
        # Select highest scoring model
        best_model = max(scores.items(), key=lambda x: x[1])
        self.logger.info(f"🎯 Model scores: {scores}")
        
        return best_model[0]
    
    def _analyze_prompt(self, prompt: str) -> Dict[str, Any]:
        """Analyze prompt to determine characteristics"""
        prompt_lower = prompt.lower()
        
        # Determine type
        prompt_type = "general"
        if any(kw in prompt_lower for kw in ["code", "function", "implement", "debug", "script", "program"]):
            prompt_type = "coding"
        elif any(kw in prompt_lower for kw in ["research", "analyze", "explain", "compare", "study"]):
            prompt_type = "research"
        elif any(kw in prompt_lower for kw in ["what", "how", "define", "simple"]) and len(prompt) < 100:
            prompt_type = "simple"
        
        # Determine complexity
        complexity = "simple"
        if len(prompt) > 500 or any(kw in prompt_lower for kw in ["complex", "detailed", "comprehensive"]):
            complexity = "complex"
        elif len(prompt) > 200:
            complexity = "medium"
        
        # Determine urgency
        urgency = "normal"
        if any(kw in prompt_lower for kw in ["urgent", "asap", "quickly", "fast"]):
            urgency = "high"
        elif any(kw in prompt_lower for kw in ["whenever", "no rush", "eventually"]):
            urgency = "low"
        
        return {
            "type": prompt_type,
            "complexity": complexity,
            "urgency": urgency,
            "length": len(prompt),
            "keywords": self._extract_keywords(prompt)
        }
    
    def _extract_keywords(self, prompt: str) -> List[str]:
        """Extract key words from prompt"""
        # Simple keyword extraction - could be enhanced with NLP
        words = prompt.lower().split()
        keywords = []
        
        important_words = [
            "python", "javascript", "code", "function", "api", "database",
            "research", "analyze", "explain", "create", "build", "design",
            "security", "vulnerability", "network", "system", "data"
        ]
        
        for word in words:
            if word in important_words:
                keywords.append(word)
        
        return keywords[:5]  # Top 5 keywords
    
    def _execute_with_ai(self, model_name: str, prompt: str, context: str) -> Tuple[str, float, Dict[str, Any]]:
        """Execute prompt with specified AI model"""
        config = self.ai_configs[model_name]
        full_prompt = f"{context}\n\n{prompt}" if context else prompt
        
        if model_name == "claude_code":
            return self._call_claude_code(full_prompt, config)
        elif model_name == "claude_api":
            return self._call_claude_api(full_prompt, config)
        elif model_name == "openai":
            return self._call_openai(full_prompt, config)
        elif model_name == "ollama":
            return self._call_ollama(full_prompt, config)
        else:
            raise ValueError(f"Unknown AI model: {model_name}")
    
    def _call_claude_code(self, prompt: str, config: Dict[str, Any]) -> Tuple[str, float, Dict[str, Any]]:
        """Call Claude Code CLI"""
        try:
            result = subprocess.run(
                config["command"] + [prompt],
                capture_output=True,
                text=True,
                timeout=config["timeout"]
            )
            
            if result.returncode == 0:
                cost = len(prompt) * config["cost_per_token"]
                return result.stdout, cost, {
                    "tokens_used": len(prompt),
                    "method": "cli"
                }
            else:
                raise Exception(f"Claude Code error: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            raise Exception("Claude Code timeout")
        except FileNotFoundError:
            raise Exception("Claude Code not installed")
    
    def _call_claude_api(self, prompt: str, config: Dict[str, Any]) -> Tuple[str, float, Dict[str, Any]]:
        """Call Claude API"""
        try:
            import anthropic
            
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise Exception("No Anthropic API key found")
            
            client = anthropic.Anthropic(api_key=api_key)
            
            response = client.messages.create(
                model=config["model"],
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Calculate cost
            input_tokens = len(prompt) // 4  # Rough estimate
            output_tokens = len(response.content[0].text) // 4
            cost = (input_tokens * config["cost_input"] + output_tokens * config["cost_output"]) / 1000
            
            return response.content[0].text, cost, {
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "model": config["model"]
            }
            
        except Exception as e:
            raise Exception(f"Claude API error: {str(e)}")
    
    def _call_openai(self, prompt: str, config: Dict[str, Any]) -> Tuple[str, float, Dict[str, Any]]:
        """Call OpenAI API"""
        try:
            import openai
            
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise Exception("No OpenAI API key found")
            
            openai.api_key = api_key
            
            response = openai.ChatCompletion.create(
                model=config["model"],
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2000
            )
            
            usage = response.usage
            cost = (usage.prompt_tokens * config["cost_input"] + 
                   usage.completion_tokens * config["cost_output"]) / 1000
            
            return response.choices[0].message.content, cost, {
                "input_tokens": usage.prompt_tokens,
                "output_tokens": usage.completion_tokens,
                "model": config["model"]
            }
            
        except Exception as e:
            raise Exception(f"OpenAI error: {str(e)}")
    
    def _call_ollama(self, prompt: str, config: Dict[str, Any]) -> Tuple[str, float, Dict[str, Any]]:
        """Call local Ollama"""
        try:
            result = subprocess.run([
                "ollama", "run", config["model"], prompt
            ], capture_output=True, text=True, timeout=config["timeout"])
            
            if result.returncode == 0:
                return result.stdout, 0.0, {  # Local model, no cost
                    "model": config["model"],
                    "method": "local"
                }
            else:
                raise Exception(f"Ollama error: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            raise Exception("Ollama timeout")
        except FileNotFoundError:
            raise Exception("Ollama not installed")
    
    def _learn_from_interaction(self, prompt: str, model: str, success: bool, 
                               cost: float, execution_time: float, metadata: Dict[str, Any]):
        """Learn from AI interaction results"""
        prompt_analysis = self._analyze_prompt(prompt)
        
        # Store pattern learning
        self.memory.backend.learn_task_pattern(
            pattern_type=prompt_analysis["type"],
            pattern_data=prompt_analysis,
            success=success,
            cost=cost,
            execution_time=execution_time,
            ai_model=model
        )
        
        # Update preferences if successful
        if success:
            current_pref = self.memory.recall("preferences", "preferred_ai_model")
            if not current_pref or current_pref != model:
███╗   ███╗██╗███╗   ██╗██╗███╗   ███╗███████╗
████╗ ████║██║████╗  ██║██║████╗ ████║██╔════╝
██╔████╔██║██║██╔██╗ ██║██║██╔████╔██║█████╗  
██║╚██╔╝██║██║██║╚██╗██║██║██║╚██╔╝██║██╔══╝  
██║ ╚═╝ ██║██║██║ ╚████║██║██║ ╚═╝ ██║███████╗
╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═╝╚═╝     ╚═╝╚══════╝",
    
    def _get_fallback_model(self, failed_model: str) -> str:
        """Get fallback model when primary fails"""
        fallback_chain = {
            "claude_code": "claude_api",
            "claude_api": "openai", 
            "openai": "ollama",
            "ollama": "claude_api"
        }
        return fallback_chain.get(failed_model, "ollama")
    
    def get_session_summary(self) -> Dict[str, Any]:
        """Get summary of current session"""
        total_cost = sum(self.session_costs.values())
        
        return {
            "session_id": self.memory.session_id,
            "total_cost": total_cost,
            "cost_breakdown": self.session_costs.copy(),
            "memory_stats": self.memory.get_stats(),
            "ai_configs": self.ai_configs
        }
    
    def optimize_for_cost(self, enable: bool = True):
        """Enable/disable cost optimization mode"""
        if enable:
            self.memory.remember("preferences", "cost_optimization", True, importance=8)
            self.logger.info("💰 Cost optimization enabled")
        else:
            self.memory.remember("preferences", "cost_optimization", False, importance=8)
            self.logger.info("🚀 Performance optimization enabled")
    
    def get_ai_recommendations(self, prompt: str) -> Dict[str, Any]:
        """Get AI model recommendations without executing"""
        prompt_analysis = self._analyze_prompt(prompt)
        context = self._build_context(prompt, "")
        
        recommendations = {}
        
        for model_name in self.ai_configs.keys():
            # Calculate suitability score
            score = 0.0
            config = self.ai_configs[model_name]
            
            for strength in config["strengths"]:
                if strength in prompt_analysis["type"]:
                    score += 10.0
            
            # Add cost factor
            estimated_cost = self._estimate_cost(prompt, model_name)
            cost_score = max(0, (0.1 - estimated_cost) * 100)
            score += cost_score
            
            recommendations[model_name] = {
                "suitability_score": score,
                "estimated_cost": estimated_cost,
                "strengths": config["strengths"],
                "reasoning": self._explain_recommendation(model_name, prompt_analysis, score)
            }
        
        # Sort by score
        sorted_recs = dict(sorted(recommendations.items(), key=lambda x: x[1]["suitability_score"], reverse=True))
        
        return {
            "prompt_analysis": prompt_analysis,
            "recommendations": sorted_recs,
            "top_choice": list(sorted_recs.keys())[0]
        }
    
    def _estimate_cost(self, prompt: str, model_name: str) -> float:
        """Estimate cost for prompt with given model"""
        config = self.ai_configs[model_name]
        
        if model_name == "ollama":
            return 0.0
        elif model_name == "claude_code":
            return len(prompt) * config["cost_per_token"]
        else:
            # API-based models
            input_tokens = len(prompt) // 4
            output_tokens = min(1000, input_tokens)  # Estimate output
            return (input_tokens * config["cost_input"] + output_tokens * config["cost_output"]) / 1000
    
    def _explain_recommendation(self, model_name: str, analysis: Dict[str, Any], score: float) -> str:
        """Generate explanation for model recommendation"""
        config = self.ai_configs[model_name]
        
        reasons = []
        
        if analysis["type"] in config["strengths"]:
            reasons.append(f"Specialized in {analysis['type']} tasks")
        
        if model_name == "ollama":
            reasons.append("Free local processing")
        elif score > 15:
            reasons.append("High suitability score")
        
        if analysis["complexity"] == "simple" and "simple" in config["strengths"]:
            reasons.append("Optimized for simple queries")
        
        return "; ".join(reasons) if reasons else "General capability match"

if __name__ == "__main__":
    # Test BORG AI Router
    router = BorgAIRouter()
    
    # Test different types of prompts
    test_prompts = [
        "What is Python?",
        "Write a function to calculate fibonacci numbers",
        "Research the latest developments in quantum computing",
        "Debug this JavaScript code: console.log('hello world'"
    ]
    
    for prompt in test_prompts:
        print(f"\n🧪 Testing: {prompt}")
        
        # Get recommendations
        recs = router.get_ai_recommendations(prompt)
        print(f"Top recommendation: {recs['top_choice']}")
        
        # Route request
        response, model, cost, metadata = router.route_request(prompt)
        print(f"Used: {model}, Cost: ${cost:.4f}")
        print(f"Response preview: {response[:100]}...")
    
    # Show session summary
    summary = router.get_session_summary()
    print(f"\n📊 Session Summary:")
    print(f"Total cost: ${summary['total_cost']:.4f}")
    print(f"Cost breakdown: {summary['cost_breakdown']}")
    
    print("\n🤖 BORG AI Router test completed!")