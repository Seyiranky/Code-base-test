from rest_framework.permissions import BasePermission, SAFE_METHODS
import logging

log = logging.getLogger(__name__)


class IsSectorAgent(BasePermission):
    
    def has_permission(self, req, view):
        if not req.user or not req.user.is_authenticated:
            return False
        return req.user.user_type == 'AGENT'
    
    def has_object_permission(self, req, view, obj):
        if hasattr(obj, 'origin_sector'):
            return obj.origin_sector == req.user.sector
        
        if hasattr(obj, 'sector'):
            return obj.sector == req.user.sector
        
        return False


class IsGovOfficial(BasePermission):
    
    def has_permission(self, req, view):
        if not req.user or not req.user.is_authenticated:
            return False
        
        if req.user.user_type != 'GOV_OFFICIAL':
            return False
        
        if req.method not in SAFE_METHODS:
            log.warning(
                f"Government official {req.user.username} attempted "
                f"{req.method} operation (denied)"
            )
            return False
        
        return True
    
    def has_object_permission(self, req, view, obj):
        return req.method in SAFE_METHODS


class IsDriver(BasePermission):
    
    def has_permission(self, req, view):
        if not req.user or not req.user.is_authenticated:
            return False
        return req.user.user_type == 'DRIVER'
    
    def has_object_permission(self, req, view, obj):
        if hasattr(obj, 'assigned_driver'):
            return obj.assigned_driver == req.user
        
        return False


class IsCustomer(BasePermission):
    
    def has_permission(self, req, view):
        if not req.user or not req.user.is_authenticated:
            return False
        return req.user.user_type == 'CUSTOMER'
    
    def has_object_permission(self, req, view, obj):
        if hasattr(obj, 'sender'):
            return obj.sender == req.user
        
        if hasattr(obj, 'receiver'):
            return obj.receiver == req.user
        
        if hasattr(obj, 'id') and hasattr(req.user, 'id'):
            return obj.id == req.user.id
        
        return False


class IsVerifiedUser(BasePermission):
    
    def has_permission(self, req, view):
        if not req.user or not req.user.is_authenticated:
            return False
        
        if not req.user.is_verified:
            log.info(
                f"User {req.user.username} attempted access without verification"
            )
            return False
        
        return True


class IsAdminOrReadOnly(BasePermission):
    
    def has_permission(self, req, view):
        if not req.user or not req.user.is_authenticated:
            return False
        
        if req.user.user_type == 'ADMIN' or req.user.is_staff:
            return True
        
        return req.method in SAFE_METHODS