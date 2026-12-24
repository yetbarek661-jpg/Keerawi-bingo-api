
from payments.telebirr import create_pending, attach_proof, confirm, decline

def start_deposit(user_id, amount, method="telebirr"):
    return create_pending(user_id, amount, method)

def submit_proof(user_id, reference, proof):
    return attach_proof(reference, user_id, proof)

def admin_confirm(ref):
    return confirm(ref)

def admin_decline(ref):
    return decline(ref)
