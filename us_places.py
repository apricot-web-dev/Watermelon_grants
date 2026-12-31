"""Disambiguate US municipalities without rejecting genuine diaspora projects."""
import re

EXCLUDED_FUNDERS = {'363330462'}  # Crown Family Foundation, user preference
# Recipient registrations in the IRS exempt organizations files.
LOCAL_RECIPIENTS = set('''750975622 751525201 752060941 752144079 752178947
752818330 812990138 262420298 273670205 340367377 351510093 352111962
371190183 464347566 813645901'''.split())

municipal = re.compile(r'''\b(?:
 (?:city|town|village|borough|township)\s+of\s+palestine
 |(?:east|new|west|south|north)\s+palestine
 |e\.?\s+palestine(?=\s+(?:ohio|oh)|$)
 |palestine(?:,?\s+|\s*[-/]\s*)(?:tx|texas|oh|ohio|illinois|il|arkansas|ar|indiana|pennsylvania|pa|mississippi|ms|missouri|mo|kentucky|ky|west\s+virginia|wv|north\s+carolina|nc)
 |palestinepublic\s+library
 |historic\s+palestine\s+inc
 |palestine\s+(?:legacy\s+residences|academic\s+foundation|commandery)
 |palestine,\s*in(?=\s+\d{5}|$)
 |palestine\s+(?:city\s+(?:hall|council)|isd|independent\s+school|public\s+library|high\s+school|baptist|ymca|police|principal\s+health|grade\s+school|cusd|library\s+memorial|firefighters|fire\s+department|regional\s+med(?:ical)?|rmc\s+ems|rotary|junior\s+service\s+league|toys\s+for\s+tots|babe\s+ruth|prowlers|youth\s+baseball|community\s+theat(?:re|er)|(?:community\s+)?food\s+(?:bank|pantry)|senior\s+citizens?\s+activity|preservation\s+project\w*|now\s+program|village\s+community|united\s+methodist|missionary\s+baptist|(?:bible|lutheran|christian)\s+church)
 |palestine[-/\s]+(?:wheatley|hutsonville)
 |(?:meals\s+on\s+wheels|stockpot|living\s+alternatives|church\s+of\s+christ|presbyterian\s+church)\s+of\s+palestine
 |(?:lake|paint|united\s+way|we\s+care|autism\s+superhero)\s+palestine
 |(?:first\s+presby|grace\s+bible)\s+church[-\s]+palestine
)\b''',re.I|re.X)

def clean(text,local=False):
    if not text or 'palestine' not in text.lower():
        return text
    text=re.sub(r'palestine\s+principal\s+health\w*',' ',text,flags=re.I)
    if local:
        return re.sub(r'\bpalestine\b',' ',text,flags=re.I)
    return municipal.sub(' ',text)
