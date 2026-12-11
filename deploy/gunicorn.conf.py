# 19장: Gunicorn 설정. 서버에서 /srv/erp/app 에 저장소를 두는 기준.
bind = '127.0.0.1:8000'      # nginx 만 이 주소로 들어온다
workers = 3                  # CPU 코어 수 × 2 + 1 을 넘지 않게. 20명 회사는 3이면 충분
timeout = 60
accesslog = '-'
errorlog = '-'
