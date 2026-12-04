import simpy 
from orbit.simulator.gateway import BankNode
from orbit.simulator.gateway import BankState


"""
    Injects deterministic outages into bank nodes at specific simulation times.

    Used for reproducible benchmark scenarios.

    Equivalent to a Java chaos engineering component.
    """

def __init__(self, env: simpy.Environment, banks: dict[str, BankNode]): 
    self.env = env
    self.banks = banks

def schedule_outage(self, bank_name: str, start_time: float, duration:float, state: BankState = BankState.DOWN):

     """Schedule a deterministic outage. Call before env.run()."""
     self.run_outage(bank_name, start_time, duration, state)


def run_outage(self, bank_name: str, start_time: float, duration: float, state: BankState = BankState.DOWN):
       """SimPy generator. Internal — do not call directly."""
       yield self.env.timeout(start_time)
       self.banks[bank_name].set_state(state)
       print(f"  [T={self.env.now:>6.0f}s] ⚠  FAULT → {bank_name} {state.value}")

       yield self.env.timeout(duration)
       self.banks[bank_name].state = BankState.HEALTHY
       print(f"  [T={self.env.now:>6.0f}s] ✓  RECOVERY → {bank_name} HEALTHY")

 

