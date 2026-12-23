"""
Ticket processing service with automatic assignment using CrewAI
"""
import json
import re
from typing import Dict, Optional
from database import Database
from agents import create_ticket_processing_crew, extract_json_from_text
from email_service import EmailService
from config import ORG_CONTEXT

class TicketProcessor:
    def __init__(self):
        self.db = Database()
        self.email_service = EmailService()
    
    
    def process_ticket(self, ticket_id: int) -> Dict:
        """Assign ticket using deterministic routing and run optional CrewAI analysis."""

        ticket = self.db.get_ticket(ticket_id)

        if not ticket:
            return {"error": "Ticket not found"}

        if ticket.get("status") =="resolved":
            return {"error": "Cannot reprocess a resolved or closed ticket."}

        self.db.add_ticket_log(
            ticket_id,
            "processing_started",
            "system",
            "Ticket routing started."
        )

        try:
            # STEP 1: Determine manager from the actual ticket.
            assignment_info = self._recommend_assignment(ticket)

            # STEP 2: Find the correct manager.
            manager = self._assign_manager(
                ticket_id,
                assignment_info["recommended_manager_role"],
                assignment_info["assignment_reason"]
            )

            if not manager:
                return {"error": "No active manager found for the required role."}

            # STEP 3: Default classification.
            # Ticket assignment does not depend on CrewAI.
            classification = {
                "severity": "P2",
                "priority": "medium",
                "category": str(
                    ticket.get("category") or "other"
                ).strip().lower()
            }

            # Preserve in-progress status when an existing ticket is reprocessed.
            new_status = (
                "in_progress"
                if ticket.get("status") == "in_progress"
                else "assigned"
            )

            # STEP 4: SAVE ASSIGNMENT BEFORE CALLING CREWAI.
            self.db.update_ticket(
                ticket_id,
                severity=classification["severity"],
                priority=classification["priority"],
                category=classification["category"],
                assigned_manager_id=manager["id"],
                assigned_manager_email=manager["email"],
                assignment_reason=assignment_info["assignment_reason"],
                status=new_status
            )

            updated_ticket = self.db.get_ticket(ticket_id)

            self.db.add_ticket_log(
                ticket_id,
                "assigned",
                "system",
                f"Ticket assigned to {manager['name']} ({manager['role']}).",
                {
                    "manager_id": manager["id"],
                    "manager_role": manager["role"],
                    "reason": assignment_info["assignment_reason"]
                }
            )

            # STEP 5: CrewAI analysis is optional.
            # Invalid API credentials will not undo the assignment.
            ai_error = None

            try:
                crew = create_ticket_processing_crew(
                    ticket["title"],
                    ticket["description"]
                )

                result = crew.kickoff()

                self.db.save_agent_result(
                    ticket_id,
                    "crew_processing",
                    str(result)
                )

                ai_classification = self._extract_classification(str(result))

                # AI continues to determine severity and priority.
                classification["severity"] = ai_classification.get(
                    "severity",
                    classification["severity"]
                )

                classification["priority"] = ai_classification.get(
                    "priority",
                    classification["priority"]
                )

                # Preserve the category explicitly selected by the customer.
                selected_category = ticket.get("category")

                if selected_category:
                    classification["category"] = selected_category
                else:
                    # AI classification is used only when the user
                    # did not select a category.
                    classification["category"] = ai_classification.get(
                        "category",
                        "other"
                    )

                # Update severity and priority.
                # Do not overwrite a category selected by the customer.
                update_fields = {
                    "severity": classification["severity"],
                    "priority": classification["priority"]
                }

                if not selected_category:
                    update_fields["category"] = classification["category"]

                self.db.update_ticket(ticket_id, **update_fields)

                # Fetch the latest saved ticket details.
                updated_ticket = self.db.get_ticket(ticket_id)

            except Exception as ai_exc:
                ai_error = str(ai_exc)

                self.db.add_ticket_log(
                    ticket_id,
                    "ai_processing_failed",
                    "system",
                    f"Ticket remains assigned. CrewAI analysis failed: {ai_error}"
                )

            # STEP 6: Email notification.
            email_sent = self.email_service.send_ticket_assignment_notification(
                manager_email=manager["email"],
                manager_name=manager["name"],
                ticket_number=ticket["ticket_number"],
                ticket_title=ticket["title"],
                ticket_description=ticket["description"],
                assignment_reason=assignment_info["assignment_reason"],
                severity=classification["severity"],
                priority=classification["priority"]
            )

            self.db.add_ticket_log(
                ticket_id,
                "processing_completed",
                "system",
                "Ticket assignment completed. "
                + (
                    "AI analysis completed."
                    if not ai_error
                    else "AI analysis unavailable."
                )
            )

            return {
                "success": True,
                "ticket": updated_ticket,
                "classification": classification,
                "assignment": assignment_info,
                "ai_error": ai_error,
                "email_sent": email_sent
            }

        except Exception as e:
            error_msg = f"Error processing ticket: {str(e)}"

            self.db.add_ticket_log(
                ticket_id,
                "processing_error",
                "system",
                error_msg
            )

            return {"error": error_msg}
        
    @staticmethod
    def _recommend_assignment(ticket: Dict) -> Dict:
        """Recommend a manager using actual ticket content, not AI instructions."""

        text = " ".join(
            str(ticket.get(field) or "")
            for field in ("category", "title", "description")
        ).lower()

        # Payment and billing issues
        if any(word in text for word in [
            "payment", "billing", "refund", "deduct",
            "transaction", "purchase", "invoice", "charge"
        ]):
            role = "Backend Lead"
            reason = "Payment or billing issue requiring backend investigation."

        # API, authentication and database issues
        elif any(word in text for word in [
            "api", "token", "401", "403", "unauthorized",
            "authentication", "login", "otp", "password",
            "database", "sql", "webhook", "backend", "worker"
        ]):
            role = "Backend Lead"
            reason = "API, authentication, database or backend issue."

        # Infrastructure and networking
        elif any(word in text for word in [
            "dns", "network", "cdn", "buffering", "streaming",
            "video", "latency", "packet loss", "infrastructure",
            "server down", "outage", "connection reset",
            "autoscaling"
        ]):
            role = "SRE Lead"
            reason = "Infrastructure, networking or streaming issue."

        # Testing and reproduction
        elif any(word in text for word in [
            "regression", "test case", "testing",
            "reproduce", "reproduction", "qa"
        ]):
            role = "QA Lead"
            reason = "Testing or issue reproduction required."

        # Architecture and engineering planning
        elif any(word in text for word in [
            "architecture", "system design",
            "design review", "technical debt"
        ]):
            role = "Tech Lead"
            reason = "Architecture or engineering planning required."

        # Default
        else:
            role = "Support Manager"
            reason = "General customer issue requiring support investigation."

        return {
            "recommended_manager_role": role,
            "assignment_reason": reason,
            "action_items": []
        }

    def _extract_classification(self, result_text: str) -> Dict:
        """Extract severity, priority, and category from agent result"""
        classification = {
            'severity': 'P2',
            'priority': 'medium',
            'category': 'other'
        }
        
        # Try to extract JSON
        json_data = extract_json_from_text(result_text)
        if json_data:
            classification.update({
                'severity': json_data.get('severity', 'P2'),
                'priority': json_data.get('priority', 'medium'),
                'category': json_data.get('category', 'other')
            })
        
        # Fallback: try to extract from text
        severity_match = re.search(r'(P[012]|P0|P1|P2)', result_text, re.IGNORECASE)
        if severity_match:
            classification['severity'] = severity_match.group(1).upper()
        
        priority_keywords = {
            'high': ['high', 'critical', 'urgent', 'immediate'],
            'low': ['low', 'minor', 'non-critical']
        }
        result_lower = result_text.lower()
        for priority, keywords in priority_keywords.items():
            if any(kw in result_lower for kw in keywords):
                classification['priority'] = priority
                break
        
        category_keywords = {
            'payment': ['payment', 'billing', 'deduct', 'unlock', 'purchase'],
            'video': ['video', 'streaming', 'buffering', 'playback'],
            'auth': ['login', 'otp', 'authentication', 'password'],
            'performance': ['slow', 'performance', 'dashboard', 'load'],
            'crash': ['crash', 'error', 'exception', 'fail']
        }
        for category, keywords in category_keywords.items():
            if any(kw in result_lower for kw in keywords):
                classification['category'] = category
                break
        
        return classification
    
    def _extract_assignment_info(self, result_text: str) -> Dict:
        """Extract manager assignment recommendation from agent result"""
        assignment_info = {
            'recommended_manager_role': None,
            'assignment_reason': '',
            'action_items': []
        }
        
        # Try to extract JSON
        json_data = extract_json_from_text(result_text)
        if json_data:
            assignment_info.update({
                'recommended_manager_role': json_data.get('recommended_manager_role'),
                'assignment_reason': json_data.get('assignment_reason', ''),
                'action_items': json_data.get('action_items', [])
            })
        
        # Fallback: try to extract from text
        
        result_lower = result_text.lower()
        
        for role in manager_roles:
            if role.lower() in result_lower:
                assignment_info['recommended_manager_role'] = role
                break
        
        # Extract assignment reason
        reason_patterns = [
            r'assignment reason[:\s]+([^\n]+)',
            r'should handle[:\s]+([^\n]+)',
            r'recommended[:\s]+([^\n]+)'
        ]
        for pattern in reason_patterns:
            match = re.search(pattern, result_text, re.IGNORECASE)
            if match:
                assignment_info['assignment_reason'] = match.group(1).strip()
                break
        
        return assignment_info

    def _assign_manager(
        self,
        ticket_id: int,
        recommended_role: str,
        reason: str
    ) -> Optional[Dict]:
        """Assign a manager based on role recommendation."""
        role_mapping = {
            'sre': 'SRE Lead',
            'infra': 'SRE Lead',
            'backend': 'Backend Lead',
            'api': 'Backend Lead',
            'support': 'Support Manager',
            'customer': 'Support Manager',
            'qa': 'QA Lead',
            'test': 'QA Lead',
            'tech': 'Tech Lead',
            'engineering': 'Tech Lead'
        }

        recommended_role_lower = recommended_role.lower()
        for keyword, role in role_mapping.items():
            if keyword in recommended_role_lower:
                manager = self.db.get_manager_by_role(role)
                if manager:
                    return manager

        manager = self.db.get_manager_by_role(recommended_role)
        if manager:
            return manager

        return self.db.get_manager_by_role('Support Manager')
