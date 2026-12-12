for t in base low; do
 for s in fx16.py fx17.py fx18.py fx19.py fx20.py fx22.py fx23.py fx24.py fx25.py; do echo "== $t $s"; timeout 2400 python rp.py $t $s base > rp_$t.$s.log 2>&1; echo rc $?; done
 echo "== $t run_b8 FX"; timeout 3600 python rp.py $t run_b8.py FX base > rp_$t.b8.log 2>&1; echo rc $?
 echo "== $t ml21"; OMP_NUM_THREADS=4 timeout 3600 python rp.py $t ml21.py base > rp_$t.ml21.log 2>&1; echo rc $?
done
