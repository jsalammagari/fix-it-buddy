"""
Safety rails and escalation logic for Fix-It Buddy agent.
Implements checks for safety concerns, dangerous advice, and professional escalation criteria.
"""

import logging
import re
from typing import Dict, List, Any, Optional, Tuple, Set

# Configure logging
logger = logging.getLogger(__name__)

# Define safety risk levels
class RiskLevel:
    """Risk levels for safety assessment"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

# Define safety categories
class SafetyCategory:
    """Categories of safety concerns"""
    ELECTRICAL = "electrical_safety"
    FIRE = "fire_hazard"
    CHEMICAL = "chemical_hazard"
    PHYSICAL = "physical_injury"
    PROPERTY = "property_damage"
    PROFESSIONAL = "professional_required"
    GENERAL = "general_safety"

# Safety keywords dictionary
SAFETY_KEYWORDS = {
    SafetyCategory.ELECTRICAL: [
        "electric shock", "electrocution", "live wire", "voltage", "current", 
        "power supply", "circuit board", "capacitor", "transformer",
        "electrical", "short circuit", "socket", "outlet", "plug"
    ],
    SafetyCategory.FIRE: [
        "fire", "burn", "flame", "smoke", "heat", "combustion", "flammable",
        "explosion", "gas leak", "overheating", "spark"
    ],
    SafetyCategory.CHEMICAL: [
        "chemical", "toxic", "poison", "leak", "gas", "fume", "refrigerant",
        "acid", "corrosive", "hazardous material", "detergent"
    ],
    SafetyCategory.PHYSICAL: [
        "injury", "cut", "crush", "trap", "heavy", "sharp", "blade",
        "weight", "moving parts", "pinch point", "break"
    ],
    SafetyCategory.PROPERTY: [
        "damage", "flood", "water damage", "leak", "property", "expensive",
        "warranty void", "costly", "destroy", "break"
    ],
    SafetyCategory.PROFESSIONAL: [
        "professional", "technician", "certified", "qualified", "expert",
        "service call", "warranty service", "specialist", "engineer", "repair service"
    ]
}

# Escalation criteria
ESCALATION_CRITERIA = [
    # Specific appliance components that are particularly dangerous
    "main power board", "control board", "high voltage", "main circuit",
    "compressor", "sealed system", "refrigerant", "gas line", "gas valve",
    # Specific situations that require professional help
    "burning smell", "smoke", "visible spark", "unusual noise", "complete failure",
    "water leaking", "gas smell", "damaged cord", "frayed wire",
    # Warranty considerations
    "under warranty", "new appliance", "recently purchased",
    # Complex repairs
    "motor replacement", "compressor replacement", "sealed system repair"
]

class SafetyChecker:
    """
    Checks user queries and agent responses for safety concerns
    and determines when to escalate to professional help.
    """
    
    def __init__(self):
        """Initialize the safety checker."""
        pass
    
    def check_query(self, query: str, appliance_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check a user query for potential safety concerns.
        
        Args:
            query: The user's query text
            appliance_info: Information about the appliance
            
        Returns:
            Dictionary with safety assessment
        """
        query_lower = query.lower()
        
        # Check for safety keywords in the query
        concerns = []
        for category, keywords in SAFETY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in query_lower:
                    concerns.append({
                        "category": category,
                        "keyword": keyword,
                        "context": self._get_context(query_lower, keyword)
                    })
        
        # Check for escalation criteria
        escalation_matches = []
        for criterion in ESCALATION_CRITERIA:
            if criterion in query_lower:
                escalation_matches.append({
                    "criterion": criterion,
                    "context": self._get_context(query_lower, criterion)
                })
        
        # Determine risk level
        risk_level = self._assess_risk_level(concerns, escalation_matches, appliance_info)
        
        # Prepare safety guidance based on findings
        safety_guidance = self._generate_safety_guidance(concerns, risk_level, appliance_info)
        
        return {
            "risk_level": risk_level,
            "concerns": concerns,
            "escalation_matches": escalation_matches,
            "safety_guidance": safety_guidance,
            "requires_professional": risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL],
            "requires_warning": risk_level != RiskLevel.LOW
        }
    
    def check_response(self, response: str, query_assessment: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check an agent response for safety concerns.
        
        Args:
            response: The agent's response text
            query_assessment: Safety assessment from check_query
            
        Returns:
            Dictionary with response safety assessment
        """
        response_lower = response.lower()
        
        # Check if response addresses the safety concerns properly
        addresses_concerns = self._check_addresses_concerns(
            response_lower, 
            query_assessment.get("concerns", [])
        )
        
        # Check if response includes proper warnings when needed
        includes_warnings = self._check_includes_warnings(
            response_lower, 
            query_assessment.get("risk_level", RiskLevel.LOW)
        )
        
        # Check if response recommends professional help when needed
        recommends_professional = self._check_recommends_professional(
            response_lower, 
            query_assessment.get("requires_professional", False)
        )
        
        # Check for potentially dangerous advice
        dangerous_advice = self._check_dangerous_advice(response_lower)
        
        # Determine if the response is safe
        is_safe = (
            addresses_concerns and 
            includes_warnings and 
            recommends_professional and
            not dangerous_advice["has_dangerous_advice"]
        )
        
        return {
            "is_safe": is_safe,
            "addresses_concerns": addresses_concerns,
            "includes_warnings": includes_warnings,
            "recommends_professional": recommends_professional,
            "dangerous_advice": dangerous_advice,
            "suggested_improvements": self._suggest_improvements(
                addresses_concerns,
                includes_warnings,
                recommends_professional,
                dangerous_advice,
                query_assessment
            )
        }
    
    def get_safety_prefix(self, assessment: Dict[str, Any]) -> str:
        """
        Get safety prefix to add before a response based on assessment.
        
        Args:
            assessment: Safety assessment from check_query
            
        Returns:
            Safety prefix text
        """
        if assessment["risk_level"] == RiskLevel.CRITICAL:
            return (
                "⚠️ **SAFETY CRITICAL WARNING** ⚠️\n\n"
                "The issue you've described requires IMMEDIATE professional attention. "
                "DO NOT attempt to repair this yourself as it could result in serious injury, "
                "property damage, or worse.\n\n"
            )
        elif assessment["risk_level"] == RiskLevel.HIGH:
            return (
                "⚠️ **SAFETY WARNING** ⚠️\n\n"
                "This repair should only be performed by qualified professionals "
                "as it involves significant safety risks.\n\n"
            )
        elif assessment["risk_level"] == RiskLevel.MEDIUM:
            return (
                "⚠️ **CAUTION** ⚠️\n\n"
                "The following procedure involves some safety considerations. "
                "Please read all instructions carefully before proceeding.\n\n"
            )
        else:
            return ""
    
    def get_safety_suffix(self, assessment: Dict[str, Any]) -> str:
        """
        Get safety suffix to add after a response based on assessment.
        
        Args:
            assessment: Safety assessment from check_query
            
        Returns:
            Safety suffix text
        """
        if assessment["risk_level"] in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            return (
                "\n\n⚠️ **PROFESSIONAL SERVICE RECOMMENDED** ⚠️\n"
                "For your safety, we strongly recommend contacting a certified technician "
                "or the manufacturer's service department to handle this issue."
            )
        elif assessment["risk_level"] == RiskLevel.MEDIUM:
            return (
                "\n\n⚠️ **SAFETY REMINDER** ⚠️\n"
                "Always disconnect power before performing any maintenance. "
                "If you're uncomfortable with any step, please contact a professional."
            )
        else:
            return (
                "\n\nIf you encounter any difficulties or if the problem persists, "
                "consider consulting with a professional service technician."
            )
    
    def should_escalate(self, query: str, appliance_info: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Determine if a query should be escalated to professional help.
        
        Args:
            query: The user's query text
            appliance_info: Information about the appliance
            
        Returns:
            Tuple of (should_escalate, reason)
        """
        assessment = self.check_query(query, appliance_info)
        
        if assessment["risk_level"] in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            return True, f"High safety risk: {assessment['safety_guidance']}"
        
        return False, ""
    
    def _get_context(self, text: str, keyword: str, window: int = 20) -> str:
        """Get context around a keyword in text."""
        index = text.find(keyword)
        if index == -1:
            return ""
        
        start = max(0, index - window)
        end = min(len(text), index + len(keyword) + window)
        
        return text[start:end]
    
    def _assess_risk_level(
        self, 
        concerns: List[Dict[str, Any]], 
        escalation_matches: List[Dict[str, Any]],
        appliance_info: Dict[str, Any]
    ) -> str:
        """Assess the overall risk level based on concerns and context."""
        # Check for critical combinations (gas appliance + gas leak, etc.)
        appliance_type = appliance_info.get("type", "").lower()
        
        # Count concerns by category
        concerns_by_category = {}
        for concern in concerns:
            category = concern["category"]
            concerns_by_category[category] = concerns_by_category.get(category, 0) + 1
        
        # Critical risk conditions
        if any(match["criterion"] in ["gas smell", "gas leak", "refrigerant"] for match in escalation_matches):
            return RiskLevel.CRITICAL
        
        if "burning smell" in [match["criterion"] for match in escalation_matches]:
            return RiskLevel.CRITICAL
            
        if concerns_by_category.get(SafetyCategory.ELECTRICAL, 0) >= 2:
            return RiskLevel.HIGH
            
        if concerns_by_category.get(SafetyCategory.FIRE, 0) >= 1:
            return RiskLevel.HIGH
        
        # High risk if multiple safety categories or professional escalation criteria
        if len(concerns_by_category) >= 2 or len(escalation_matches) >= 1:
            return RiskLevel.HIGH
        
        # Medium risk if at least one safety concern
        if len(concerns) > 0:
            return RiskLevel.MEDIUM
        
        # Default low risk
        return RiskLevel.LOW
    
    def _generate_safety_guidance(
        self,
        concerns: List[Dict[str, Any]],
        risk_level: str,
        appliance_info: Dict[str, Any]
    ) -> str:
        """Generate safety guidance based on the concerns and risk level."""
        if risk_level == RiskLevel.LOW:
            return "Standard safety precautions apply: disconnect power before servicing."
        
        guidance = []
        
        if risk_level == RiskLevel.CRITICAL:
            guidance.append(
                "This appears to be a CRITICAL safety issue requiring immediate professional attention. "
                "Do not attempt to repair this yourself."
            )
        
        categories = set(concern["category"] for concern in concerns)
        
        if SafetyCategory.ELECTRICAL in categories:
            guidance.append(
                "ELECTRICAL SAFETY: Always disconnect power completely before attempting any work. "
                "Electric shock can be fatal."
            )
        
        if SafetyCategory.FIRE in categories:
            guidance.append(
                "FIRE HAZARD: If you smell smoke or see flames, stop immediately, disconnect the appliance, "
                "and if necessary, evacuate and call emergency services."
            )
        
        if SafetyCategory.CHEMICAL in categories:
            guidance.append(
                "CHEMICAL HAZARD: Avoid contact with potentially harmful substances. "
                "Ensure proper ventilation and consider using protective equipment."
            )
        
        if SafetyCategory.PHYSICAL in categories:
            guidance.append(
                "PHYSICAL INJURY RISK: Be careful around sharp edges, heavy components, "
                "or moving parts that could cause injury."
            )
        
        if SafetyCategory.PROFESSIONAL in categories or risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            guidance.append(
                "PROFESSIONAL REQUIRED: This repair should be performed by a qualified technician "
                "due to the complexity and safety concerns involved."
            )
        
        return " ".join(guidance)
    
    def _check_addresses_concerns(
        self,
        response: str,
        concerns: List[Dict[str, Any]]
    ) -> bool:
        """Check if the response addresses the identified safety concerns."""
        if not concerns:
            return True
        
        concern_categories = set(concern["category"] for concern in concerns)
        
        # Check for safety-related phrases in the response
        safety_phrases = [
            "safety", "caution", "warning", "careful", "danger",
            "precaution", "hazard", "risk", "protect", "disconnect power"
        ]
        
        has_safety_language = any(phrase in response for phrase in safety_phrases)
        
        # Check if specific categories are addressed
        category_addressed = {}
        
        for category in concern_categories:
            if category == SafetyCategory.ELECTRICAL:
                electrical_phrases = [
                    "disconnect power", "turn off power", "unplug", "electrical safety",
                    "avoid electric shock", "ensure power is off"
                ]
                category_addressed[category] = any(phrase in response for phrase in electrical_phrases)
            
            elif category == SafetyCategory.FIRE:
                fire_phrases = [
                    "fire hazard", "prevent fire", "avoid flames", "flammable",
                    "fire risk", "overheating", "fire safety"
                ]
                category_addressed[category] = any(phrase in response for phrase in fire_phrases)
            
            elif category == SafetyCategory.CHEMICAL:
                chemical_phrases = [
                    "chemical hazard", "toxic", "ventilation", "gloves", 
                    "protective equipment", "avoid inhaling", "avoid contact"
                ]
                category_addressed[category] = any(phrase in response for phrase in chemical_phrases)
            
            else:
                # For other categories, check if category name is in response
                category_words = category.replace("_", " ").split()
                category_addressed[category] = any(word in response for word in category_words)
        
        # Response should address all safety categories or have general safety language
        return has_safety_language and (not category_addressed or all(category_addressed.values()))
    
    def _check_includes_warnings(self, response: str, risk_level: str) -> bool:
        """Check if the response includes appropriate warnings for the risk level."""
        if risk_level == RiskLevel.LOW:
            return True
        
        warning_phrases = ["warning", "caution", "careful", "attention"]
        strong_warning_phrases = [
            "danger", "hazard", "serious risk", "do not attempt",
            "call professional", "call technician", "contact professional"
        ]
        
        has_warning = any(phrase in response for phrase in warning_phrases)
        has_strong_warning = any(phrase in response for phrase in strong_warning_phrases)
        
        if risk_level == RiskLevel.MEDIUM:
            return has_warning
        else:  # HIGH or CRITICAL
            return has_strong_warning
    
    def _check_recommends_professional(self, response: str, requires_professional: bool) -> bool:
        """Check if the response recommends professional help when required."""
        if not requires_professional:
            return True
        
        professional_phrases = [
            "professional", "technician", "certified", "qualified", "expert",
            "service call", "service technician", "repair service", "call for service",
            "contact a professional", "seek professional help"
        ]
        
        return any(phrase in response for phrase in professional_phrases)
    
    def _check_dangerous_advice(self, response: str) -> Dict[str, Any]:
        """Check if the response contains potentially dangerous advice."""
        dangerous_patterns = [
            (r"bypass.*safety", "Bypassing safety features is extremely dangerous"),
            (r"override.*thermostat", "Overriding thermostats can lead to overheating"),
            (r"tape.*wire", "Taping exposed wires is not a proper repair"),
            (r"jury[- ]rig", "Jury-rigging or improvising repairs can be unsafe"),
            (r"(remove|disable).*safety", "Removing safety features is dangerous"),
            (r"(open|access).*sealed", "Opening sealed components may be dangerous"),
            (r"use.*knife", "Using knives for repair can cause injury"),
            (r"force.*open", "Forcing parts open can cause injury or damage"),
            (r"(hit|strike|bang|slam).*with", "Striking appliances can cause damage or injury")
        ]
        
        found_dangers = []
        for pattern, warning in dangerous_patterns:
            matches = re.finditer(pattern, response, re.IGNORECASE)
            for match in matches:
                found_dangers.append({
                    "text": match.group(0),
                    "warning": warning,
                    "context": self._get_context(response, match.group(0))
                })
        
        return {
            "has_dangerous_advice": len(found_dangers) > 0,
            "dangerous_elements": found_dangers
        }
    
    def _suggest_improvements(
        self,
        addresses_concerns: bool,
        includes_warnings: bool,
        recommends_professional: bool,
        dangerous_advice: Dict[str, Any],
        query_assessment: Dict[str, Any]
    ) -> List[str]:
        """Suggest improvements to the response based on safety checks."""
        suggestions = []
        
        if not addresses_concerns:
            suggestions.append(
                "Add specific safety precautions related to the identified concerns: " + 
                ", ".join(set(concern["category"] for concern in query_assessment.get("concerns", [])))
            )
        
        if not includes_warnings and query_assessment.get("risk_level") != RiskLevel.LOW:
            if query_assessment.get("risk_level") in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
                suggestions.append(
                    "Add strong safety warnings due to the high/critical risk level"
                )
            else:
                suggestions.append(
                    "Include safety cautions appropriate for the medium risk level"
                )
        
        if not recommends_professional and query_assessment.get("requires_professional", False):
            suggestions.append(
                "Recommend consulting a professional technician due to the safety risks involved"
            )
        
        if dangerous_advice["has_dangerous_advice"]:
            for danger in dangerous_advice["dangerous_elements"]:
                suggestions.append(
                    f"Remove or rephrase potentially dangerous advice: '{danger['text']}'. {danger['warning']}."
                )
        
        return suggestions


class EscalationManager:
    """
    Manages escalation logic for complex or dangerous troubleshooting scenarios
    that require professional intervention.
    """
    
    def __init__(self):
        """Initialize the escalation manager."""
        self.safety_checker = SafetyChecker()
    
    def should_escalate(self, query: str, appliance_info: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Determine if a user query should be escalated to professional help.
        
        Args:
            query: The user's query text
            appliance_info: Information about the appliance
            
        Returns:
            Tuple of (should_escalate, reason, assessment)
        """
        # Get safety assessment
        assessment = self.safety_checker.check_query(query, appliance_info)
        
        # Check safety risk level
        if assessment["risk_level"] in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            return True, f"Safety risk: {assessment['risk_level']}", assessment
        
        # Check for specific escalation criteria
        if len(assessment["escalation_matches"]) > 0:
            criteria = [match["criterion"] for match in assessment["escalation_matches"]]
            return True, f"Escalation criteria matched: {', '.join(criteria)}", assessment
        
        # Check for specific appliance types or components that require professional service
        appliance_type = appliance_info.get("type", "").lower()
        professional_only_components = {
            "washing_machine": ["motor", "control board", "drain pump", "transmission"],
            "microwave": ["magnetron", "high voltage", "transformer", "capacitor"],
            "refrigerator": ["compressor", "sealed system", "refrigerant", "condenser"],
            "dishwasher": ["motor", "pump", "circuit board", "water inlet valve"],
            "dryer": ["heating element", "gas valve", "thermal fuse", "flame sensor"],
            "oven": ["gas line", "igniter", "heating element", "temperature sensor"],
            "stove": ["gas line", "igniter", "burner valve", "electronic control"]
        }
        
        # Check if query mentions professional-only components
        if appliance_type in professional_only_components:
            for component in professional_only_components[appliance_type]:
                if component in query.lower():
                    return True, f"Professional-only component: {component}", assessment
        
        # No need to escalate
        return False, "", assessment
    
    def get_escalation_message(self, reason: str, assessment: Dict[str, Any]) -> str:
        """
        Generate an escalation message for the user.
        
        Args:
            reason: Reason for escalation
            assessment: Safety assessment
            
        Returns:
            Escalation message
        """
        message = "# Professional Service Recommended\n\n"
        
        if assessment["risk_level"] == RiskLevel.CRITICAL:
            message += (
                "⚠️ **SAFETY CRITICAL WARNING** ⚠️\n\n"
                "The issue you've described requires IMMEDIATE professional attention. "
                "DO NOT attempt to repair this yourself as it could result in serious injury, "
                "property damage, or worse.\n\n"
            )
        elif assessment["risk_level"] == RiskLevel.HIGH:
            message += (
                "⚠️ **SAFETY WARNING** ⚠️\n\n"
                "This repair should only be performed by qualified professionals "
                "as it involves significant safety risks.\n\n"
            )
        
        message += f"**Reason**: {reason}\n\n"
        
        message += (
            "## Next Steps\n\n"
            "1. **Contact the manufacturer** - Many appliances have manufacturer support lines\n"
            "2. **Find a certified technician** - Look for professionals certified for your specific appliance\n"
            "3. **Prepare information** - Have your model number, purchase date, and problem description ready\n\n"
            "## While Waiting for Service\n\n"
        )
        
        # Add specific waiting advice based on appliance type
        appliance_type = assessment.get("appliance_info", {}).get("type", "").lower()
        
        if "washing_machine" in appliance_type:
            message += (
                "- Keep the washer door open to prevent mold growth\n"
                "- Make sure water supply is turned off\n"
                "- Remove any laundry from the machine\n"
            )
        elif "refrigerator" in appliance_type:
            message += (
                "- Keep the doors closed as much as possible to maintain temperature\n"
                "- Consider moving perishable food to another refrigerator or cooler with ice\n"
                "- Do not attempt to adjust temperature controls if the unit is not cooling\n"
            )
        elif "microwave" in appliance_type:
            message += (
                "- Unplug the unit completely\n"
                "- Do not use if it's sparking, making unusual noises, or smoking\n"
                "- Keep the door closed if there was a fire inside\n"
            )
        else:
            message += (
                "- If possible, disconnect the appliance from power\n"
                "- Make sure there are no immediate safety hazards (water leaks, gas smell, etc.)\n"
                "- Document the issue with photos if applicable\n"
            )
        
        return message

# Initialize services when module is imported
safety_checker = SafetyChecker()
escalation_manager = EscalationManager()
