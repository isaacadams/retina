import urllib.request,json
def decide(snapshot):
    prompt='Apply SAVE20 at checkout using the correct field and button. Return field ref then button ref.\n'+snapshot
    grammar=r'''root ::= ref " " ref
ref ::= "@e" [0-9]+'''
    return ask(prompt,grammar)

def ask(prompt,grammar):
    data=dict(messages=[dict(role='user',content=prompt)],grammar=grammar,temperature=0,max_tokens=384,cache_prompt=False)
    req=urllib.request.Request('http://127.0.0.1:18755/v1/chat/completions',data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=200) as res:out=json.load(res)
    return dict(prompt=prompt,grammar=grammar,answer=out['choices'][0]['message']['content'].strip(),model=out['model'],usage=out['usage'])

def edit(source,actual,expected):
    prompt=f"""Debug this JavaScript checkout. Retina shows the right coupon amount ($20 off) but the wrong total ({actual} for a $100 item instead of {expected}). SAVE20 is a flat $20 coupon. Which line causes this discrepancy? Explain the error briefly, then give the corrected line of JavaScript. Do not hardcode the price.
"""+source
    return ask(prompt,None)

def complete(diagnosis):
    prompt=(diagnosis['prompt']+'\nDiagnosis: '+diagnosis['answer'].split('In this case:')[0]+
        '\nThe last edit failed verification ($-100). The original source was restored. Correct the faulty line. Both inputs are dollar amounts. Use only the function parameters and arithmetic, no hardcoded numbers. Output one fixed JS return statement.')
    return ask(prompt,r'''root ::= "return " arg " " op " " arg ";"
arg ::= "price" | "savings"
op ::= "+" | "-" | "*" | "/"''')
