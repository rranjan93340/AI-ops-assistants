import asyncio
import sys
import json
import argparse

from agents.planner import PlannerAgent
from agents.executor import ExecutorAgent
from agents.verifier import VerifierAgent
from schemas.models import TaskRequest

class AIOpsAssistant:
    """Main orchestrator for the AI Operations Assistant"""
    
    def __init__(self):
        self.planner = PlannerAgent()
        self.executor = ExecutorAgent()
        self.verifier = VerifierAgent()
    
    async def execute(self, task: str) -> dict:
        """Execute a complete task"""
        print(f"\n{'='*50}")
        print(f"Executing task: {task}")
        print(f"{'='*50}\n")
        
        try:
            # Planning phase
            print("[1/3] Planning...")
            plan = await self.planner.create_plan(task)
            print(f"   Created {len(plan.steps)} steps")
            for step in plan.steps:
                print(f"   - Step {step.id}: {step.description}")
            
            # Execution phase
            print(f"\n[2/3] Executing...")
            results = await self.executor.execute_plan(plan)
            
            successful_steps = len([r for r in results if r["status"] == "completed"])
            print(f"   Completed {successful_steps}/{len(results)} steps")
            
            # Verification phase
            print(f"\n[3/3] Verifying...")
            final_output = await self.verifier.verify_and_format(plan, results)
            
            print(f"\n{'='*50}")
            print("Task completed successfully!")
            print(f"{'='*50}")
            
            return {
                "status": "success",
                "plan": plan.model_dump(),
                "results": results,
                "output": final_output
            }
            
        except Exception as e:
            print(f"\nError: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }

async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="AI Operations Assistant")
    parser.add_argument("--task", type=str, help="Natural language task to execute")
    parser.add_argument("--file", type=str, help="File containing tasks (one per line)")
    parser.add_argument("--api", action="store_true", help="Start API server")
    parser.add_argument("--ui", action="store_true", help="Start Streamlit UI")
    
    args = parser.parse_args()
    
    if args.ui:
        # Start Streamlit UI
        import subprocess
        print("Starting Streamlit UI...")
        subprocess.run([sys.executable, "run_streamlit.py"])
        return
    
    if args.api:
        # Start API server
        import uvicorn
        from config.settings import settings
        print(f"Starting API server on http://{settings.host}:{settings.port}")
        uvicorn.run("api.server:app", host=settings.host, port=settings.port, reload=True)
        return
    
    assistant = AIOpsAssistant()
    
    if args.task:
        # Execute single task
        result = await assistant.execute(args.task)
        print(json.dumps(result, indent=2))
    
    elif args.file:
        # Execute tasks from file
        try:
            with open(args.file, 'r') as f:
                tasks = [line.strip() for line in f if line.strip()]
            
            for task in tasks:
                result = await assistant.execute(task)
                print(json.dumps(result, indent=2))
                print("\n" + "="*50 + "\n")
                
        except FileNotFoundError:
            print(f"File not found: {args.file}")
            sys.exit(1)
    
    else:
        # Interactive mode
        print("AI Operations Assistant")
        print("="*50)
        print("1. CLI Mode (current)")
        print("2. API Server (--api)")
        print("3. Web UI (--ui)")
        print("4. Exit")
        print("="*50)
        
        choice = input("\nSelect mode (1-4): ").strip()
        
        if choice == "1":
            print("\nInteractive CLI Mode")
            print("Type 'quit' or 'exit' to end the session")
            print("-"*50)
            
            while True:
                try:
                    task = input("\nEnter task: ").strip()
                    
                    if task.lower() in ['quit', 'exit', 'q']:
                        print("Goodbye!")
                        break
                    
                    if task:
                        result = await assistant.execute(task)
                        print(json.dumps(result, indent=2))
                        
                except KeyboardInterrupt:
                    print("\n\nGoodbye!")
                    break
                except Exception as e:
                    print(f"Error: {str(e)}")
        
        elif choice == "2":
            import uvicorn
            from config.settings import settings
            print(f"\nStarting API server on http://{settings.host}:{settings.port}")
            uvicorn.run("api.server:app", host=settings.host, port=settings.port, reload=True)
        
        elif choice == "3":
            import subprocess
            print("\nStarting Streamlit UI...")
            subprocess.run([sys.executable, "run_streamlit.py"])
        
        elif choice == "4":
            print("Goodbye!")

if __name__ == "__main__":
    asyncio.run(main())