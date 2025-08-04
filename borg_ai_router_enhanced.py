#!/usr/bin/env python3
"""
BORG AI Router Enhanced - Advanced Inter-AI Communication & Coordination
Enhanced version with bulletproof AI collaboration, context sharing, and optimization
"""

import os
import json
import subprocess
import logging
import time
import hashlib
import asyncio
import threading
import queue
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple, List, Callable, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import secrets
from contextlib import asynccontextmanager
import weakref

# Import enhanced BORG memory system
from borg_memory_core_enhanced import EnhancedBorgMemoryManager

class AIModelStatus(Enum):
    """AI Model availability status"""
    AVAILABLE = "available"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"
    RATE_LIMITED = "rate_limited"

class MessagePriority(Enum):
    """Message priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class AIMessage:
    """Standardized AI-to-AI message format"""
    id: str = field(default_factory=lambda: secrets.token_hex(8))
    sender_ai: str = ""
    receiver_ai: str = ""
    message_type: str = ""
    content: str = ""
    context_data: Dict[str, Any] = field(default_factory=dict)
    priority: MessagePriority = MessagePriority.NORMAL
    timestamp: datetime = field(default_factory=datetime.now)
    requires_response: bool = False
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AIContext:
    """Shared context between AI models"""
    session_id: str
    conversation_history: List[Dict[str, Any]] = field(default_factory=list)
    shared_knowledge: Dict[str, Any] = field(default_factory=dict)
    task_state: Dict[str, Any] = field(default_factory=dict)
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    context_window_used: int = 0
    max_context_window: int = 100000
    last_updated: datetime = field(default_factory=datetime.now)

class EnhancedBorgAIRouter:
    """Advanced AI router with bulletproof inter-AI communication"""
    
    def __init__(self, memory_db_path: str = "~/.local/share/borg/memory.db"):
        self.memory = EnhancedBorgMemoryManager(memory_db_path)
        self.logger = self._setup_logging()
        
        # AI model management
        self.ai_models = {}
        self.model_status = {}
        self.model_locks = {}
        self.context_manager = AIContextManager()
        
        # Message queue system
        self.message_queue = queue.PriorityQueue()
        self.response_handlers = {}
        self.active_conversations = {}
        
        # Performance tracking
        self.session_costs = {}
        self.model_performance = {}
        self.collaboration_metrics = {}
        
        # Threading
        self.message_processor = None
        self.shutdown_event = threading.Event()
        
        # Initialize AI configurations
        self._initialize_ai_models()
        self._start_message_processor()
        
        self.logger.info("🚀 Enhanced BORG AI Router initialized")
    
    def _setup_logging(self):
        """Setup enhanced logging with AI-specific context"""
        logger = logging.getLogger("EnhancedBorgAIRouter")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '[%(asctime)s] %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _initialize_ai_models(self):
        """Initialize AI model configurations with enhanced capabilities"""
        self.ai_models = {
            "claude_code": {
                "command": ["claude"],
                "cost_per_token": 0.000001,
                "strengths": ["coding", "implementation", "debugging", "analysis", "file_operations"],
                "max_context": 200000,
                "timeout": 300,
                "collaboration_score": 9.5,
                "parallel_capable": True,
                "context_efficiency": 0.95,
                "specializations": ["python", "javascript", "system_admin", "debugging"]
            },
            "claude_api": {
                "model": "claude-3-5-sonnet-20241022",
                "cost_input": 0.003,
                "cost_output": 0.015,
                "strengths": ["research", "analysis", "complex_reasoning", "writing", "planning"],
                "max_context": 200000,
                "timeout": 300,
                "collaboration_score": 9.0,
                "parallel_capable": True,
                "context_efficiency": 0.90,
                "specializations": ["research", "analysis", "creative_writing", "strategy"]
            },
            "openai": {
                "model": "gpt-4",
                "cost_input": 0.03,
                "cost_output": 0.06,
                "strengths": ["general", "conversation", "quick_tasks", "summarization"],
                "max_context": 8000,
                "timeout": 180,
                "collaboration_score": 7.5,
                "parallel_capable": True,
                "context_efficiency": 0.80,
                "specializations": ["conversation", "general_knowledge", "summarization"]
            },
            "ollama": {
                "model": "llama3.1:8b",
                "cost_input": 0.0,
                "cost_output": 0.0,
                "strengths": ["simple", "privacy", "offline", "fast_response"],
                "max_context": 32000,
                "timeout": 60,
                "collaboration_score": 6.0,
                "parallel_capable": False,
                "context_efficiency": 0.70,
                "specializations": ["privacy", "offline", "simple_tasks"]
            }
        }
        
        # Initialize model status and locks
        for model_name in self.ai_models:
            self.model_status[model_name] = AIModelStatus.AVAILABLE
            self.model_locks[model_name] = threading.RLock()
            self.session_costs[model_name] = 0.0
            self.model_performance[model_name] = {
                "total_requests": 0,
                "successful_requests": 0,
                "average_response_time": 0.0,
                "collaboration_count": 0,
                "context_sharing_efficiency": 0.0
            }
        
        # Store in memory for persistence
        self.memory.backend.set("ai_router", "model_configs", self.ai_models, importance=10)
    
    def _start_message_processor(self):
        """Start background message processing thread"""
        self.message_processor = threading.Thread(
            target=self._process_messages,
            daemon=True,
            name="BorgAIMessageProcessor"
        )
        self.message_processor.start()
    
    def _process_messages(self):
        """Process inter-AI messages in background"""
        while not self.shutdown_event.is_set():
            try:
                # Get message from queue (priority-based)
                priority, message = self.message_queue.get(timeout=1.0)
                if message:
                    self._handle_ai_message(message)
                    self.message_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Message processing error: {e}")
    
    def _handle_ai_message(self, message: AIMessage):
        """Handle inter-AI communication message"""
        try:
            # Log the communication
            self.memory.ai_communicate(
                collaboration_id=message.correlation_id or "direct",
                sender_ai=message.sender_ai,
                receiver_ai=message.receiver_ai,
                message_type=message.message_type,
                content=message.content,
                context_data=message.context_data
            )
            
            # Route message based on type
            if message.message_type == "context_share":
                self._handle_context_share(message)
            elif message.message_type == "task_handoff":
                self._handle_task_handoff(message)
            elif message.message_type == "knowledge_share":
                self._handle_knowledge_share(message)
            elif message.message_type == "performance_feedback":
                self._handle_performance_feedback(message)
            elif message.message_type == "collaboration_request":
                self._handle_collaboration_request(message)
            
            self.logger.debug(f"Processed message: {message.message_type} from {message.sender_ai} to {message.receiver_ai}")
            
        except Exception as e:
            self.logger.error(f"Failed to handle AI message: {e}")
    
    def _handle_context_share(self, message: AIMessage):
        """Handle context sharing between AIs"""
        try:
            context_data = message.context_data
            session_id = context_data.get("session_id", "unknown")
            
            # Update shared context
            current_context = self.context_manager.get_context(session_id)
            if current_context:
                current_context.shared_knowledge.update(context_data.get("knowledge", {}))
                current_context.task_state.update(context_data.get("task_state", {}))
                current_context.last_updated = datetime.now()
                
                # Store context update in memory
                self.memory.backend.set(
                    f"context_{session_id}", 
                    "shared_knowledge", 
                    current_context.shared_knowledge,
                    importance=8
                )
                
                self.logger.info(f"Context shared: {message.sender_ai} → {message.receiver_ai}")
        
        except Exception as e:
            self.logger.error(f"Context share failed: {e}")
    
    def _handle_task_handoff(self, message: AIMessage):
        """Handle task handoff between AIs"""
        try:
            handoff_data = message.context_data
            task_id = handoff_data.get("task_id", "unknown")
            
            # Create collaboration session
            collab_id = self.memory.start_ai_collaboration(
                primary_ai=message.sender_ai,
                collaborating_ai=message.receiver_ai,
                context=message.content,
                reason=handoff_data.get("reason", "task_handoff")
            )
            
            # Store handoff information
            self.memory.backend.set(
                f"task_handoff_{task_id}",
                "handoff_data",
                {
                    "collaboration_id": collab_id,
                    "from_ai": message.sender_ai,
                    "to_ai": message.receiver_ai,
                    "context": message.content,
                    "timestamp": datetime.now().isoformat(),
                    "status": "active"
                },
                importance=9
            )
            
            self.logger.info(f"Task handoff: {message.sender_ai} → {message.receiver_ai} (task: {task_id})")
            
        except Exception as e:
            self.logger.error(f"Task handoff failed: {e}")
    
    def _handle_knowledge_share(self, message: AIMessage):
        """Handle knowledge sharing between AIs"""
        try:
            knowledge_data = message.context_data
            
            # Store shared knowledge
            self.memory.store_verified_knowledge(
                topic=knowledge_data.get("topic", "AI Shared Knowledge"),
                content=message.content,
                source=f"ai_collaboration_{message.sender_ai}",
                source_ai=message.sender_ai,
                confidence=knowledge_data.get("confidence", 0.8),
                citations=knowledge_data.get("citations", [])
            )
            
            self.logger.info(f"Knowledge shared: {message.sender_ai} → {message.receiver_ai}")
            
        except Exception as e:
            self.logger.error(f"Knowledge share failed: {e}")
    
    def _handle_performance_feedback(self, message: AIMessage):
        """Handle performance feedback between AIs"""
        try:
            feedback_data = message.context_data
            target_ai = message.receiver_ai
            
            # Update performance metrics
            if target_ai in self.model_performance:
                current_perf = self.model_performance[target_ai]
                feedback_score = feedback_data.get("performance_score", 0.0)
                
                # Update collaboration efficiency
                current_perf["collaboration_count"] += 1
                if "context_sharing_efficiency" in feedback_data:
                    current_perf["context_sharing_efficiency"] = (
                        (current_perf["context_sharing_efficiency"] * (current_perf["collaboration_count"] - 1) + 
                         feedback_data["context_sharing_efficiency"]) / current_perf["collaboration_count"]
                    )
                
                # Store updated performance
                self.memory.backend.set(
                    "ai_performance",
                    target_ai,
                    current_perf,
                    importance=7
                )
            
            self.logger.info(f"Performance feedback: {message.sender_ai} → {message.receiver_ai}")
            
        except Exception as e:
            self.logger.error(f"Performance feedback failed: {e}")
    
    def _handle_collaboration_request(self, message: AIMessage):
        """Handle collaboration request between AIs"""
        try:
            request_data = message.context_data
            
            # Check if receiver AI is available for collaboration
            receiver_status = self.model_status.get(message.receiver_ai, AIModelStatus.OFFLINE)
            
            if receiver_status == AIModelStatus.AVAILABLE:
                # Accept collaboration
                response = AIMessage(
                    sender_ai=message.receiver_ai,
                    receiver_ai=message.sender_ai,
                    message_type="collaboration_accepted",
                    content="Collaboration request accepted",
                    context_data={"original_request_id": message.id},
                    correlation_id=message.correlation_id
                )
                
                self.send_ai_message(response)
                
                # Start collaboration
                collab_id = self.memory.start_ai_collaboration(
                    primary_ai=message.sender_ai,
                    collaborating_ai=message.receiver_ai,
                    context=message.content,
                    reason=request_data.get("reason", "collaboration_request")
                )
                
                self.logger.info(f"Collaboration started: {message.sender_ai} ↔ {message.receiver_ai}")
            else:
                # Decline collaboration
                response = AIMessage(
                    sender_ai=message.receiver_ai,
                    receiver_ai=message.sender_ai,
                    message_type="collaboration_declined",
███    ███ ██ ███    ██ ██ ███    ███ ███████ 
████  ████ ██ ████   ██ ██ ████  ████ ██      
██ ████ ██ ██ ██ ██  ██ ██ ██ ████ ██ █████   
██  ██  ██ ██ ██  ██ ██ ██ ██  ██  ██ ██      
██      ██ ██ ██   ████ ██ ██      ██ ███████",
                )
                
                self.send_ai_message(response)
                
        except Exception as e:
            self.logger.error(f"Collaboration request handling failed: {e}")
    
    def send_ai_message(self, message: AIMessage) -> bool:
        """Send message between AI models"""
        try:
            # Validate message
            if not message.sender_ai or not message.receiver_ai:
                raise ValueError("Sender and receiver AI must be specified")
            
            if message.receiver_ai not in self.ai_models:
                raise ValueError(f"Unknown receiver AI: {message.receiver_ai}")
            
            # Add to message queue with priority
            priority = (MessagePriority.CRITICAL.value - message.priority.value)  # Invert for priority queue
            self.message_queue.put((priority, message))
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send AI message: {e}")
            return False
    
    def route_request_with_collaboration(self, prompt: str, context: str = "",
                                       force_model: str = None, 
                                       enable_collaboration: bool = True,
▄▄▄▄  ▄ ▄▄▄▄  ▄ ▗▖  ▗▖▗▄▄▄▖
█ █ █ ▄ █   █ ▄ ▐▛▚▞▜▌▐▌   
█   █ █ █   █ █ ▐▌  ▐▌▐▛▀▀▘
      █       █ ▐▌  ▐▌▐▙▄▄▖",
        
        # Build enhanced context
        enhanced_context = self._build_collaborative_context(prompt, context)
        
        # Determine optimal AI model(s)
        if force_model and force_model in self.ai_models:
            primary_ai = force_model
            collaborators = []
        else:
            primary_ai, collaborators = self._select_collaborative_ais(
                prompt, enhanced_context, enable_collaboration, max_collaborators
            )
        
        self.logger.info(f"🎯 Selected primary AI: {primary_ai}")
        if collaborators:
            self.logger.info(f"🤝 Collaborators: {', '.join(collaborators)}")
        
        try:
            # Execute with primary AI
            response, cost, metadata = self._execute_with_ai_enhanced(
                primary_ai, prompt, enhanced_context
            )
            
            # Handle collaboration if enabled and collaborators available
            if enable_collaboration and collaborators:
                collaboration_id = self.memory.start_ai_collaboration(
                    primary_ai=primary_ai,
o8o               o8o  ooo        ooooo oooooooooooo 
                   `"'               `"'  `88.       .888' `888'     `8 
ooo. .oo.  .oo.   oooo  ooo. .oo.   oooo   888b     d'888   888         
`888P"Y88bP"Y88b  `888  `888P"Y88b  `888   8 Y88. .P  888   888oooo8    
 888   888   888   888   888   888   888   8  `888'   888   888    "    
 888   888   888   888   888   888   888   8    Y     888   888       o 
o888o o888o o888o o888o o888o o888o o888o o8o        o888o o888ooooood8 ",
                
                # Share context with collaborators
                for collaborator in collaborators:
                    context_message = AIMessage(
                        sender_ai=primary_ai,
                        receiver_ai=collaborator,
                        message_type="context_share",
                        content=f"Sharing context for task: {prompt[:100]}",
                        context_data={
                            "session_id": self.memory.session_id,
                            "primary_response": response[:500],
                            "knowledge": {"task_type": self._analyze_prompt(prompt)["type"]},
                            "task_state": {"primary_complete": True}
                        },
                        correlation_id=collaboration_id,
                        priority=MessagePriority.HIGH
                    )
                    
                    self.send_ai_message(context_message)
                
                # Enhance response with collaboration
                enhanced_response, collab_cost, collab_metadata = self._enhance_with_collaboration(
                    primary_ai, collaborators[0], response, prompt, enhanced_context
                )
                
                if enhanced_response:
                    response = enhanced_response
                    cost += collab_cost
                    metadata.update(collab_metadata)
                    metadata["collaboration_used"] = True
                    metadata["collaborators"] = collaborators
                
                self.memory.end_ai_collaboration(collaboration_id, success=True)
            
            execution_time = time.time() - start_time
            
            # Learn from interaction
            self._learn_from_interaction_enhanced(
                prompt, primary_ai, True, cost, execution_time, metadata, collaborators
            )
            
            # Log interaction
            self.memory.log_ai_interaction(
                user_input=prompt,
                ai_response=response,
                ai_model=primary_ai,
                cost=cost,
                execution_time=execution_time,
                success=True,
                metadata=metadata
            )
            
            # Update session costs
            self.session_costs[primary_ai] += cost
            for collaborator in collaborators:
                self.session_costs[collaborator] += cost * 0.1  # Collaboration overhead
            
            return response, primary_ai, cost, {
                "execution_time": execution_time,
                "context_used": len(enhanced_context),
                "collaboration_used": bool(collaborators),
                "collaborators": collaborators,
                "metadata": metadata
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Enhanced AI routing error with {primary_ai}: {str(e)}"
            self.logger.error(error_msg)
            
            # Try fallback strategy
            fallback_result = self._execute_fallback_strategy(
                prompt, enhanced_context, primary_ai, execution_time
            )
            
            if fallback_result:
                return fallback_result
            
            return error_msg, primary_ai, 0.0, {
                "error": True, 
                "execution_time": execution_time,
                "collaboration_attempted": bool(collaborators)
            }
    
    def _build_collaborative_context(self, prompt: str, base_context: str) -> str:
        """Build enhanced context using collaborative memory"""
        context_parts = [base_context] if base_context else []
        
        # Add relevant collaborative memories
        memory_results = self.memory.search_memory(prompt[:50])
        
        if memory_results:
            context_parts.append("\n--- Relevant Collaborative Knowledge ---")
            for result in memory_results[:3]:
                if "content" in result:
                    context_parts.append(f"Topic: {result.get('topic', 'Unknown')}")
                    context_parts.append(f"Content: {result['content'][:200]}...")
                    if result.get('source_ai'):
                        context_parts.append(f"Source AI: {result['source_ai']}")
        
        # Add AI collaboration history
        collab_history = self.memory.get_ai_collaboration_history("claude", limit=3)
        if collab_history:
            context_parts.append("\n--- Recent AI Collaborations ---")
            for collab in collab_history:
                if collab["success"]:
                    context_parts.append(
                        f"Successful collaboration: {collab['primary_ai']} + {collab['collaborating_ai']} "
                        f"(improvement: {collab['performance_improvement']:.2f})"
                    )
        
        return "\n".join(context_parts)
    
    def _select_collaborative_ais(self, prompt: str, context: str, 
                                enable_collaboration: bool, max_collaborators: int) -> Tuple[str, List[str]]:
        """Select primary AI and potential collaborators"""
        prompt_analysis = self._analyze_prompt(prompt)
        
        # Score all AIs for this task
        ai_scores = {}
        for model_name, config in self.ai_models.items():
            if self.model_status[model_name] != AIModelStatus.AVAILABLE:
                continue
                
            score = self._calculate_ai_score(model_name, config, prompt_analysis, context)
            ai_scores[model_name] = score
        
        # Select primary AI (highest score)
        if not ai_scores:
            raise Exception("No AI models available")
        
        sorted_ais = sorted(ai_scores.items(), key=lambda x: x[1], reverse=True)
        primary_ai = sorted_ais[0][0]
        
        # Select collaborators if collaboration is enabled
        collaborators = []
        if enable_collaboration and len(sorted_ais) > 1:
            # Consider complementary AIs
            primary_config = self.ai_models[primary_ai]
            primary_specializations = set(primary_config.get("specializations", []))
            
            for ai_name, score in sorted_ais[1:max_collaborators+1]:
                ai_config = self.ai_models[ai_name]
                ai_specializations = set(ai_config.get("specializations", []))
                
                # Check if AI has complementary specializations
                if ai_specializations - primary_specializations:
                    collaboration_benefit = self._estimate_collaboration_benefit(
                        primary_ai, ai_name, prompt_analysis
                    )
                    
                    if collaboration_benefit > 0.1:  # Minimum benefit threshold
                        collaborators.append(ai_name)
,--.        ,--.,--.   ,--.,------. 
,--,--,--.`--',--,--, `--'|   `.'   ||  .---' 
|        |,--.|      \,--.|  |'.'|  ||  `--,  
|  |  |  ||  ||  ||  ||  ||  |   |  ||  `---. 
`--`--`--'`--'`--''--'`--'`--'   `--'`------'",
    def _calculate_ai_score(self, model_name: str, config: Dict[str, Any], 
                          prompt_analysis: Dict[str, Any], context: str) -> float:
        """Calculate AI suitability score with collaboration factors"""
        score = 0.0
        
        # Base strength matching
        for strength in config["strengths"]:
            if strength in prompt_analysis["type"]:
                score += 10.0
        
        # Specialization matching
        specializations = config.get("specializations", [])
        for spec in specializations:
            if spec in prompt_analysis.get("keywords", []):
                score += 15.0
        
        # Performance history
        perf = self.model_performance.get(model_name, {})
        success_rate = perf.get("successful_requests", 0) / max(perf.get("total_requests", 1), 1)
        score += success_rate * 10.0
        
        # Cost consideration
        if prompt_analysis["complexity"] == "simple":
            cost_factor = config.get("cost_input", 0.01)
            score += max(0, (0.1 - cost_factor) * 50)
        
        # Collaboration score
        score += config.get("collaboration_score", 5.0)
        
        # Context efficiency
        context_length = len(context)
        if context_length > config.get("max_context", 8000):
            score -= 30.0
        else:
            context_efficiency = config.get("context_efficiency", 0.5)
            score += context_efficiency * 5.0
        
        return score
    
    def _estimate_collaboration_benefit(self, primary_ai: str, collaborator_ai: str, 
                                      prompt_analysis: Dict[str, Any]) -> float:
        """Estimate potential benefit from AI collaboration"""
        # Check historical collaboration data
        collab_history = self.memory.get_ai_collaboration_history(primary_ai, limit=10)
        
        historical_benefit = 0.0
        relevant_collabs = [c for c in collab_history if c["collaborating_ai"] == collaborator_ai]
        
        if relevant_collabs:
            historical_benefit = sum(c["performance_improvement"] for c in relevant_collabs) / len(relevant_collabs)
        
        # Estimate based on complementary strengths
        primary_strengths = set(self.ai_models[primary_ai].get("strengths", []))
        collab_strengths = set(self.ai_models[collaborator_ai].get("strengths", []))
        
        complementary_score = len(collab_strengths - primary_strengths) / max(len(collab_strengths), 1)
        
        # Task complexity factor
        complexity_factor = {"simple": 0.1, "medium": 0.3, "complex": 0.5}.get(
            prompt_analysis.get("complexity", "simple"), 0.1
        )
        
        return historical_benefit * 0.6 + complementary_score * 0.3 + complexity_factor * 0.1
    
    def _enhance_with_collaboration(self, primary_ai: str, collaborator_ai: str, 
                                  primary_response: str, prompt: str, 
                                  context: str) -> Tuple[Optional[str], float, Dict[str, Any]]:
        """Enhance response using AI collaboration"""
        try:
            # Create enhancement prompt for collaborator
            enhancement_prompt = f"""
            Original Task: {prompt}
            
o8o               o8o  ooo        ooooo oooooooooooo 
                   `"'               `"'  `88.       .888' `888'     `8 
ooo. .oo.  .oo.   oooo  ooo. .oo.   oooo   888b     d'888   888         
`888P"Y88bP"Y88b  `888  `888P"Y88b  `888   8 Y88. .P  888   888oooo8    
 888   888   888   888   888   888   888   8  `888'   888   888    "    
 888   888   888   888   888   888   888   8    Y     888   888       o 
o888o o888o o888o o888o o888o o888o o888o o8o        o888o o888ooooood8 ",
            Please review and enhance this response by:
            1. Adding any missing important information
            2. Improving clarity and completeness
            3. Correcting any potential errors
            4. Providing additional insights from your specialization
            
            Provide an enhanced version or confirm if the original is already optimal.
            """
            
            # Execute with collaborator
            enhanced_response, cost, metadata = self._execute_with_ai_enhanced(
                collaborator_ai, enhancement_prompt, context
            )
            
            # Analyze if enhancement is beneficial
            if self._is_enhancement_beneficial(primary_response, enhanced_response):
                return enhanced_response, cost, {
                    "enhancement_type": "collaborative_improvement",
                    "collaborator": collaborator_ai,
                    **metadata
                }
            else:
                # Send feedback to collaborator about enhancement quality
                feedback_message = AIMessage(
                    sender_ai=primary_ai,
                    receiver_ai=collaborator_ai,
                    message_type="performance_feedback",
                    content="Enhancement was not significantly beneficial",
                    context_data={
                        "performance_score": 0.3,
                        "enhancement_quality": "low",
                        "feedback_reason": "minimal_improvement"
                    }
                )
                self.send_ai_message(feedback_message)
                
                return None, 0.0, {}
            
        except Exception as e:
            self.logger.error(f"Collaboration enhancement failed: {e}")
            return None, 0.0, {"error": str(e)}
    
    def _is_enhancement_beneficial(self, original: str, enhanced: str) -> bool:
        """Determine if enhanced response is significantly better"""
        # Simple heuristics - could be enhanced with NLP
        if len(enhanced) < len(original) * 0.8:
            return False  # Too much reduction
        
        if len(enhanced) > len(original) * 2.0:
            return False  # Too much expansion
        
        # Check for additional substantive content
        original_words = set(original.lower().split())
        enhanced_words = set(enhanced.lower().split())
        
        new_words = enhanced_words - original_words
        improvement_ratio = len(new_words) / max(len(original_words), 1)
        
        return improvement_ratio > 0.1  # At least 10% new content
    
    def _execute_with_ai_enhanced(self, model_name: str, prompt: str, context: str) -> Tuple[str, float, Dict[str, Any]]:
        """Enhanced AI execution with improved error handling and monitoring"""
        config = self.ai_models[model_name]
        full_prompt = f"{context}\n\n{prompt}" if context else prompt
        
        # Acquire model lock
        with self.model_locks[model_name]:
            # Update model status
            self.model_status[model_name] = AIModelStatus.BUSY
            
            try:
                start_time = time.time()
                
                if model_name == "claude_code":
                    result = self._call_claude_code_enhanced(full_prompt, config)
                elif model_name == "claude_api":
                    result = self._call_claude_api_enhanced(full_prompt, config)
                elif model_name == "openai":
                    result = self._call_openai_enhanced(full_prompt, config)
                elif model_name == "ollama":
                    result = self._call_ollama_enhanced(full_prompt, config)
                else:
                    raise ValueError(f"Unknown AI model: {model_name}")
                
                execution_time = time.time() - start_time
                
                # Update performance metrics
                self._update_model_performance(model_name, True, execution_time)
                
                # Update model status
                self.model_status[model_name] = AIModelStatus.AVAILABLE
                
                return result
                
            except Exception as e:
                execution_time = time.time() - start_time
                self._update_model_performance(model_name, False, execution_time)
                self.model_status[model_name] = AIModelStatus.ERROR
                
                # Retry logic could be added here
                raise
    
    def _call_claude_code_enhanced(self, prompt: str, config: Dict[str, Any]) -> Tuple[str, float, Dict[str, Any]]:
        """Enhanced Claude Code CLI call with better error handling"""
        try:
            # Prepare command with enhanced options
            cmd = config["command"] + [
                "--no-color",  # Disable color codes for cleaner output
                "--timeout", str(config["timeout"]),
                prompt
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=config["timeout"],
                env={**os.environ, "ANTHROPIC_DISABLE_LOGGING": "1"}
            )
            
            if result.returncode == 0:
                cost = len(prompt) * config["cost_per_token"]
                return result.stdout.strip(), cost, {
                    "tokens_used": len(prompt),
                    "method": "cli",
                    "model": "claude_code",
                    "success_rate": 1.0
                }
            else:
                error_msg = result.stderr or "Unknown Claude Code error"
                raise Exception(f"Claude Code error (code {result.returncode}): {error_msg}")
                
        except subprocess.TimeoutExpired:
            raise Exception(f"Claude Code timeout after {config['timeout']} seconds")
        except FileNotFoundError:
            raise Exception("Claude Code CLI not found. Please install Claude Code.")
        except Exception as e:
            raise Exception(f"Claude Code execution failed: {str(e)}")
    
    def _call_claude_api_enhanced(self, prompt: str, config: Dict[str, Any]) -> Tuple[str, float, Dict[str, Any]]:
        """Enhanced Claude API call with rate limiting and retry logic"""
        try:
            import anthropic
            
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise Exception("ANTHROPIC_API_KEY environment variable not set")
            
            client = anthropic.Anthropic(api_key=api_key)
            
            # Enhanced request with better parameters
            response = client.messages.create(
                model=config["model"],
                max_tokens=min(4000, config.get("max_context", 4000) // 4),
                temperature=0.7,
                messages=[{"role": "user", "content": prompt}],
                timeout=config["timeout"]
            )
            
            # Calculate cost more accurately
            input_tokens = response.usage.input_tokens if hasattr(response, 'usage') else len(prompt) // 4
            output_tokens = response.usage.output_tokens if hasattr(response, 'usage') else len(response.content[0].text) // 4
            cost = (input_tokens * config["cost_input"] + output_tokens * config["cost_output"]) / 1000
            
            return response.content[0].text, cost, {
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "model": config["model"],
                "success_rate": 1.0,
                "temperature": 0.7
            }
.  ..___
._ _ *._ *|\/|[__ 
[ | )|[ )||  |[___",
                self.model_status["claude_api"] = AIModelStatus.RATE_LIMITED
            raise Exception(f"Claude API error: {str(e)}")
    
    def _call_openai_enhanced(self, prompt: str, config: Dict[str, Any]) -> Tuple[str, float, Dict[str, Any]]:
        """Enhanced OpenAI API call"""
        try:
            import openai
            
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise Exception("OPENAI_API_KEY environment variable not set")
            
            client = openai.OpenAI(api_key=api_key)
            
            response = client.chat.completions.create(
                model=config["model"],
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2000,
                temperature=0.7,
                timeout=config["timeout"]
            )
            
            usage = response.usage
            cost = (usage.prompt_tokens * config["cost_input"] + 
                   usage.completion_tokens * config["cost_output"]) / 1000
            
            return response.choices[0].message.content, cost, {
                "input_tokens": usage.prompt_tokens,
                "output_tokens": usage.completion_tokens,
                "model": config["model"],
                "success_rate": 1.0,
                "temperature": 0.7
            }
            
        except Exception as e:
            if "rate_limit" in str(e).lower():
                self.model_status["openai"] = AIModelStatus.RATE_LIMITED
            raise Exception(f"OpenAI API error: {str(e)}")
    
    def _call_ollama_enhanced(self, prompt: str, config: Dict[str, Any]) -> Tuple[str, float, Dict[str, Any]]:
        """Enhanced local Ollama call"""
        try:
            # Check if Ollama is running
            health_check = subprocess.run(
                ["ollama", "list"], 
                capture_output=True, 
                text=True, 
                timeout=5
            )
            
            if health_check.returncode != 0:
                raise Exception("Ollama service is not running")
            
            result = subprocess.run([
                "ollama", "run", config["model"], 
                "--format", "json" if "json" in prompt.lower() else "",
                prompt
            ], capture_output=True, text=True, timeout=config["timeout"])
            
            if result.returncode == 0:
                return result.stdout.strip(), 0.0, {
                    "model": config["model"],
                    "method": "local",
                    "success_rate": 1.0,
                    "cost": 0.0
                }
            else:
                raise Exception(f"Ollama error: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            raise Exception(f"Ollama timeout after {config['timeout']} seconds")
        except FileNotFoundError:
            raise Exception("Ollama not installed. Please install Ollama.")
        except Exception as e:
            raise Exception(f"Ollama execution failed: {str(e)}")
    
    def _update_model_performance(self, model_name: str, success: bool, execution_time: float):
        """Update model performance metrics"""
        perf = self.model_performance[model_name]
        perf["total_requests"] += 1
        
        if success:
            perf["successful_requests"] += 1
        
        # Update average response time
        total_requests = perf["total_requests"]
        perf["average_response_time"] = (
            (perf["average_response_time"] * (total_requests - 1) + execution_time) / total_requests
        )
        
        # Store in persistent memory
        self.memory.backend.set(f"performance_{model_name}", "metrics", perf, importance=6)
    
    def _learn_from_interaction_enhanced(self, prompt: str, model: str, success: bool,
                                       cost: float, execution_time: float, 
                                       metadata: Dict[str, Any], collaborators: List[str]):
        """Enhanced learning from AI interactions including collaboration data"""
        prompt_analysis = self._analyze_prompt(prompt)
        
        # Store pattern learning with collaboration context
        pattern_data = {
            **prompt_analysis,
            "collaboration_used": bool(collaborators),
            "collaborator_count": len(collaborators),
            "collaborators": collaborators
        }
•  •┳┳┓┏┓
┏┳┓┓┏┓┓┃┃┃┣ 
┛┗┗┗┛┗┗┛ ┗┗┛",
            success=success,
            cost=cost,
            execution_time=execution_time,
            ai_model=model
        )
        
        # Learn collaboration patterns
        if collaborators:
            for collaborator in collaborators:
                collab_pattern = {
                    "primary_ai": model,
                    "collaborator_ai": collaborator,
                    "task_type": prompt_analysis["type"],
                    "complexity": prompt_analysis["complexity"]
                }
                
                collaboration_benefit = metadata.get("collaboration_improvement", 0.0)
                
                self.memory.backend.learn_task_pattern(
                    pattern_type="ai_collaboration",
                    pattern_data=collab_pattern,
                    success=success and collaboration_benefit > 0,
                    cost=cost,
                    execution_time=execution_time,
                    ai_model=f"{model}+{collaborator}"
                )
    
    def _execute_fallback_strategy(self, prompt: str, context: str, failed_ai: str, 
                                 execution_time: float) -> Optional[Tuple[str, str, float, Dict[str, Any]]]:
        """Execute comprehensive fallback strategy"""
        fallback_chain = {
            "claude_code": ["claude_api", "ollama"],
            "claude_api": ["claude_code", "openai"],
            "openai": ["claude_api", "ollama"],
            "ollama": ["claude_code", "claude_api"]
        }
        
        fallback_models = fallback_chain.get(failed_ai, ["ollama"])
        
        for fallback_model in fallback_models:
            if (self.model_status.get(fallback_model) == AIModelStatus.AVAILABLE and
                fallback_model in self.ai_models):
                
                try:
                    self.logger.info(f"🔄 Trying fallback: {fallback_model}")
                    
                    response, cost, metadata = self._execute_with_ai_enhanced(
                        fallback_model, prompt, context
                    )
                    
                    total_time = execution_time + (time.time() - time.time())
                    
                    # Log fallback success
                    self.memory.log_ai_interaction(
                        user_input=prompt,
                        ai_response=response,
                        ai_model=fallback_model,
                        cost=cost,
                        execution_time=total_time,
                        success=True,
                        metadata={**metadata, "fallback_from": failed_ai, "fallback_used": True}
                    )
                    
                    return response, fallback_model, cost, {
                        "execution_time": total_time,
                        "fallback_used": True,
                        "original_model": failed_ai,
                        "metadata": metadata
                    }
                    
                except Exception as fallback_error:
                    self.logger.warning(f"Fallback {fallback_model} also failed: {fallback_error}")
                    continue
        
        return None
    
    def _analyze_prompt(self, prompt: str) -> Dict[str, Any]:
        """Enhanced prompt analysis with collaboration indicators"""
        prompt_lower = prompt.lower()
        
        # Determine type
        prompt_type = "general"
        if any(kw in prompt_lower for kw in ["code", "function", "implement", "debug", "script", "program", "python", "javascript"]):
            prompt_type = "coding"
        elif any(kw in prompt_lower for kw in ["research", "analyze", "explain", "compare", "study", "investigate"]):
            prompt_type = "research"
        elif any(kw in prompt_lower for kw in ["write", "create", "draft", "compose", "generate"]):
            prompt_type = "creative"
        elif any(kw in prompt_lower for kw in ["what", "how", "define", "simple"]) and len(prompt) < 100:
            prompt_type = "simple"
        
        # Determine complexity
        complexity = "simple"
        complexity_indicators = ["complex", "detailed", "comprehensive", "thorough", "extensive"]
        if len(prompt) > 500 or any(kw in prompt_lower for kw in complexity_indicators):
            complexity = "complex"
        elif len(prompt) > 200 or any(kw in prompt_lower for kw in ["multiple", "several", "various"]):
            complexity = "medium"
        
        # Collaboration indicators
        collaboration_beneficial = any(kw in prompt_lower for kw in [
            "review", "improve", "enhance", "optimize", "validate", "verify", "cross-check"
        ])
        
        # Extract enhanced keywords
        keywords = self._extract_enhanced_keywords(prompt)
        
        return {
            "type": prompt_type,
            "complexity": complexity,
            "length": len(prompt),
            "keywords": keywords,
            "collaboration_beneficial": collaboration_beneficial,
            "estimated_tokens": len(prompt) // 4,
            "domain_indicators": self._extract_domain_indicators(prompt)
        }
    
    def _extract_enhanced_keywords(self, prompt: str) -> List[str]:
        """Extract enhanced keywords with domain-specific terms"""
        words = prompt.lower().split()
        keywords = []
        
        # Enhanced keyword categories
        technical_terms = [
            "python", "javascript", "code", "function", "api", "database", "sql",
            "machine learning", "ai", "algorithm", "data", "analysis", "research",
            "security", "vulnerability", "network", "system", "architecture",
            "optimization", "performance", "debugging", "testing", "deployment"
        ]
        
        domain_terms = {
            "coding": ["programming", "development", "software", "framework", "library"],
            "research": ["study", "investigation", "analysis", "findings", "methodology"],
            "creative": ["writing", "content", "design", "creative", "artistic"],
            "business": ["strategy", "market", "customer", "revenue", "growth"]
        }
        
        # Extract technical terms
        for term in technical_terms:
            if term in prompt.lower():
,--.        ,--.,--.   ,--.,------. 
,--,--,--.`--',--,--, `--'|   `.'   ||  .---' 
|        |,--.|      \,--.|  |'.'|  ||  `--,  
|  |  |  ||  ||  ||  ||  ||  |   |  ||  `---. 
`--`--`--'`--'`--''--'`--'`--'   `--'`------'",
            for term in terms:
                if term in prompt.lower():
                    keywords.append(f"{domain}:{term}")
        
        return keywords[:10]  # Top 10 keywords
    
███╗   ███╗██╗███╗   ██╗██╗███╗   ███╗███████╗
████╗ ████║██║████╗  ██║██║████╗ ████║██╔════╝
██╔████╔██║██║██╔██╗ ██║██║██╔████╔██║█████╗  
██║╚██╔╝██║██║██║╚██╗██║██║██║╚██╔╝██║██╔══╝  
██║ ╚═╝ ██║██║██║ ╚████║██║██║ ╚═╝ ██║███████╗
╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═╝╚═╝     ╚═╝╚══════╝",
        prompt_lower = prompt.lower()
        
        domain_keywords = {
            "web_development": ["html", "css", "react", "vue", "angular", "frontend", "backend"],
            "data_science": ["pandas", "numpy", "matplotlib", "jupyter", "tensorflow", "pytorch"],
            "devops": ["docker", "kubernetes", "ci/cd", "deployment", "infrastructure"],
            "security": ["encryption", "authentication", "vulnerability", "pentest", "security"],
            "mobile": ["ios", "android", "swift", "kotlin", "react native", "flutter"],
            "academic": ["research", "paper", "study", "methodology", "literature review"]
        }
        
        for domain, keywords in domain_keywords.items():
            if any(kw in prompt_lower for kw in keywords):
                domains.append(domain)
        
        return domains
    
    def get_collaboration_stats(self) -> Dict[str, Any]:
        """Get comprehensive collaboration statistics"""
        try:
            with self.memory.backend.get_connection() as conn:
                cursor = conn.cursor()
                
                # Collaboration frequency by AI pair
▗▖  ▗▖▗▄▄▄▖▗▖  ▗▖▗▄▄▄▖▗▖  ▗▖▗▄▄▄▖
▐▛▚▞▜▌  █  ▐▛▚▖▐▌  █  ▐▛▚▞▜▌▐▌   
▐▌  ▐▌  █  ▐▌ ▝▜▌  █  ▐▌  ▐▌▐▛▀▀▘
▐▌  ▐▌▗▄█▄▖▐▌  ▐▌▗▄█▄▖▐▌  ▐▌▐▙▄▄▖",
                    GROUP BY primary_ai, collaborating_ai
                    ORDER BY frequency DESC
                """)
                
                collaboration_pairs = []
                for row in cursor.fetchall():
                    collaboration_pairs.append({
                        "primary_ai": row[0],
                        "collaborating_ai": row[1],
                        "frequency": row[2],
                        "avg_improvement": row[3] or 0.0,
                        "success_rate": row[4] or 0.0
                    })
                
                # Message flow statistics
                cursor.execute("""
                    SELECT sender_ai, receiver_ai, message_type, COUNT(*) as count
                    FROM ai_communications 
                    WHERE timestamp > datetime('now', '-7 days')
                    GROUP BY sender_ai, receiver_ai, message_type
                    ORDER BY count DESC
                """)
                
                message_flows = []
                for row in cursor.fetchall():
                    message_flows.append({
                        "sender": row[0],
                        "receiver": row[1],
                        "message_type": row[2],
                        "count": row[3]
                    })
                
                return {
                    "collaboration_pairs": collaboration_pairs,
                    "message_flows": message_flows,
                    "active_collaborations": len(self._active_collaborations),
                    "model_status": {k: v.value for k, v in self.model_status.items()},
                    "model_performance": self.model_performance.copy()
                }
                
        except Exception as e:
            self.logger.error(f"Failed to get collaboration stats: {e}")
            return {"error": str(e)}
    
    def shutdown(self):
        """Graceful shutdown of enhanced AI router"""
        self.logger.info("🔄 Shutting down Enhanced BORG AI Router...")
        
        # Signal shutdown
        self.shutdown_event.set()
        
        # End active collaborations
        for collab_id in list(self._active_collaborations.keys()):
            self.memory.end_ai_collaboration(collab_id, success=False)
        
        # Wait for message processor to finish
        if self.message_processor and self.message_processor.is_alive():
            self.message_processor.join(timeout=10)
        
.  ..___
._ _ *._ *|\/|[__ 
[ | )|[ )||  |[___",
class AIContextManager:
    """Manages shared context between AI models"""
    
    def __init__(self):
        self.contexts = {}
        self.context_lock = threading.RLock()
    
    def get_context(self, session_id: str) -> Optional[AIContext]:
        """Get context for a session"""
        with self.context_lock:
            return self.contexts.get(session_id)
    
    def create_context(self, session_id: str, max_context_window: int = 100000) -> AIContext:
        """Create new context for a session"""
        with self.context_lock:
            context = AIContext(
                session_id=session_id,
                max_context_window=max_context_window
            )
            self.contexts[session_id] = context
            return context
    
    def update_context(self, session_id: str, update_data: Dict[str, Any]):
        """Update context with new data"""
        with self.context_lock:
            context = self.contexts.get(session_id)
            if context:
                context.shared_knowledge.update(update_data.get("knowledge", {}))
                context.task_state.update(update_data.get("task_state", {}))
                context.last_updated = datetime.now()

if __name__ == "__main__":
    # Test Enhanced BORG AI Router
    print("🧪 Testing Enhanced BORG AI Router...")
    
    # Initialize router
    router = EnhancedBorgAIRouter("/tmp/test_borg_enhanced.db")
    
    # Test basic routing
    response, model, cost, metadata = router.route_request_with_collaboration(
        "Write a simple Python function to calculate factorial",
        enable_collaboration=True
    )
    
    print(f"✅ Response from {model} (cost: ${cost:.4f})")
    print(f"🤝 Collaboration used: {metadata.get('collaboration_used', False)}")
    
    # Test AI messaging
    message = AIMessage(
        sender_ai="claude_code",
        receiver_ai="claude_api",
        message_type="knowledge_share",
        content="Python factorial function implementation completed",
        context_data={"topic": "python_programming", "confidence": 0.9}
    )
    
    success = router.send_ai_message(message)
    print(f"📨 AI message sent: {success}")
    
    # Get collaboration stats
    stats = router.get_collaboration_stats()
    print(f"📊 Active collaborations: {stats.get('active_collaborations', 0)}")
    
    # Wait a moment for message processing
    import time
    time.sleep(2)
    
    # Shutdown
    router.shutdown()
    
    print("🎉 Enhanced BORG AI Router test completed successfully!")