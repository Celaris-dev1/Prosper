"""
Game-specific code validators
Currently supports Roblox Lua validation
"""
from typing import Dict, List, Tuple
import re


class CodeValidator:
    """Base validator class"""
    
    async def validate(self, files: Dict[str, str]) -> Dict:
        """
        Validate code
        Returns: {valid: bool, errors: [], warnings: []}
        """
        errors = []
        warnings = []
        
        for filename, content in files.items():
            file_errors, file_warnings = await self.validate_file(filename, content)
            errors.extend(file_errors)
            warnings.extend(file_warnings)
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "file_count": len(files)
        }
    
    async def validate_file(self, filename: str, content: str) -> Tuple[List, List]:
        """Validate single file. Override in subclasses."""
        return [], []


class RobloxValidator(CodeValidator):
    """Roblox Lua code validator"""
    
    ROBLOX_RULES = {
        "server_directory": "ServerScriptService",
        "client_directory": "StarterPlayer/StarterCharacterScripts",
        "remote_directory": "ReplicatedStorage/Remotes",
        "wait_function": "task.wait",  # Deprecated: wait()
        "datastore_prefix": "player_",
        "shutdown_handler": "game:BindToClose()"
    }
    
    async def validate(self, files: Dict[str, str]) -> Dict:
        """
        Validate Roblox project structure
        """
        errors = []
        warnings = []
        
        # Check 1: File organization
        server_files = [f for f in files.keys() if ".server.lua" in f]
        client_files = [f for f in files.keys() if ".client.lua" in f]
        remote_files = [f for f in files.keys() if "Remote" in f or "Signal" in f]
        
        if not server_files and not client_files:
            errors.append("No .server.lua or .client.lua files found")
        
        # Check 2: Server-side logic
        for filename in server_files:
            content = files[filename]
            
            # Check 2a: Client logic in server
            if "game.Players.LocalPlayer" in content:
                errors.append(f"{filename}: LocalPlayer should only be in client scripts")
            
            # Check 2b: Deprecated wait()
            if re.search(r'\bwait\s*\(', content):
                warnings.append(f"{filename}: Use task.wait() instead of wait()")
            
            # Check 2c: Has shutdown handler
            if not re.search(r'game\s*:\s*BindToClose', content):
                warnings.append(f"{filename}: Consider adding game:BindToClose() handler")
        
        # Check 3: Client-side logic
        for filename in client_files:
            content = files[filename]
            
            # Check 3a: No server modification
            if re.search(r'game\.ServerScriptService', content):
                errors.append(f"{filename}: Client cannot modify ServerScriptService")
            
            # Check 3b: Using RemoteEvents correctly
            if "RemoteEvent" in content:
                if not re.search(r'ReplicatedStorage', content) and not re.search(r'ServerScriptService', content):
                    warnings.append(f"{filename}: RemoteEvents should be in ReplicatedStorage or referenced from server")
        
        # Check 4: DataStore safety
        for filename, content in files.items():
            if "DataStore" in content:
                # Check for player ID prefix
                if not re.search(r"player\s*id|user\s*id", content.lower()):
                    warnings.append(f"{filename}: DataStore keys should include player ID for isolation")
                
                # Check for error handling
                if not re.search(r"pcall|try|catch", content):
                    warnings.append(f"{filename}: DataStore calls should have error handling (pcall)")
        
        # Check 5: Deprecated APIs
        deprecated_apis = [
            (r'\bscript\.Parent\.Parent', "Use script.Parent instead"),
            (r'\bplayer\.Character', "Cache Character reference; it changes on respawn"),
            (r'table\.insert.*ipairs', "Use table.insert() and ipairs() separately"),
        ]
        
        for filename, content in files.items():
            for pattern, message in deprecated_apis:
                if re.search(pattern, content):
                    warnings.append(f"{filename}: {message}")
        
        # Overall result
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "structure": {
                "server_files": len(server_files),
                "client_files": len(client_files),
                "remote_files": len(remote_files)
            },
            "recommendations": [
                "Use async/await patterns (coroutines) for multi-step operations",
                "Implement proper error handling with pcall for all Remote calls",
                "Use instance replication instead of RemoteFunctions when possible",
                "Organize code into modules in ServerScriptService/Modules"
            ]
        }
    
    async def validate_file(self, filename: str, content: str) -> Tuple[List, List]:
        """Validate single Roblox file"""
        errors = []
        warnings = []
        
        # Basic Lua syntax check
        if content.count("local") > content.count("end"):
            warnings.append(f"{filename}: Possible missing 'end' statement")
        
        if '""' in content or "''" in content:
            warnings.append(f"{filename}: Empty string found (possible typo)")
        
        return errors, warnings


# Validator registry
VALIDATORS = {
    "roblox": RobloxValidator(),
}


async def validate_game_code(game_type: str, files: Dict[str, str]) -> Dict:
    """
    Validate game code
    Returns validation result
    """
    validator = VALIDATORS.get(game_type.lower())
    
    if not validator:
        return {
            "valid": True,
            "warnings": [f"No validator for game type '{game_type}'"],
            "errors": []
        }
    
    return await validator.validate(files)
