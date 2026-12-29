"""Resume original proof with nonrecursive checkpoint coefficient decode."""
from examples import three_loop_stage5_vp05_remaining_final_upper_exact_resume as resume
from examples import three_loop_stage5_vp05_exact_checkpoint_parse as parser

def main():
    from examples import three_loop_stage5_vp05_remaining_final_upper_exact as proof
    original=proof.decode
    proof.decode=parser.resume_decode
    print("VP05_UPPER_RESUME_ITERATIVE_CHECKPOINT_DECODE",flush=True)
    try:return resume.main()
    finally:proof.decode=original

if __name__=="__main__":main()
