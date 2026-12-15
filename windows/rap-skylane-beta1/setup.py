from pathlib import Path
import tempfile, sys, traceback, os, shutil, contextlib
home=Path(__file__).resolve().parent
os.chdir(home)
def install(xp):
    import build_c182t_package as donor
    import build_c182t_rap_mission as rap
    from check_c182t_rap_mission import verify
    aircraft=xp/'Aircraft'
    stock=aircraft/'Laminar Research/Cessna 172 SP'
    foil=xp/'Airfoils/NACA 2412 (popular).afl'
    if not (stock/'Cessna_172SP_G1000.acf').is_file() or not foil.is_file():
        raise ValueError('Select the X-Plane 12 folder containing Aircraft and Airfoils. The stock C172 SP G1000 and NACA 2412 are required.')
    if not (stock/'plugins/xlua/win_x64/xlua.xpl').is_file():
        raise ValueError('Stock Windows XLua plugin missing. Repair the stock C172 SP first.')
    dest=aircraft/'CAP'
    targets=[dest/('RAP '+v+' Beta 1') for v in ('182T','T182T')]
    for path in targets:
        if path.exists() or path.is_symlink():
            raise FileExistsError(f'Already present. Move both Beta 1 folders outside Aircraft before reinstalling. {path}')
    if shutil.disk_usage(aircraft).free < 2*1024**3:
        raise ValueError('Please free at least 2 GB on the simulator drive.')
    with tempfile.TemporaryDirectory(dir=aircraft,prefix='rap-') as tmp:
        stage=Path(tmp)
        base=stage/'base'
        print('Building the Skylane from local stock files...',flush=True)
        donor.main(['--source-dir',str(stock),'--flightgear-donor',str(home/'donor'),'--target-dir',str(base),'--cap-c172-livery',str(stage/'unused')])
        for i,path in enumerate(targets):
            print('Building and checking',path.name,flush=True)
            out=stage/str(i)
            rap.build(base,out,home/'kit',bool(i),foil,home/'kit')
            verify(out,bool(i))
            shutil.copy2(home/'Readme.txt',out/'RAP-Readme.txt')
        source=stage/'0/RAP-Source'
        source.mkdir()
        for item in home.iterdir():
            if item.name in ('donor','rap182'):
                shutil.copytree(item,source/item.name)
            elif item.suffix in ('.py','.json','.txt'):
                shutil.copy2(item,source)
        shutil.copy2(home/'runtime/LICENSE.txt',source/'Python-LICENSE.txt')
        shutil.copytree(next((home/'runtime').glob('pillow-*.dist-info/licenses')),source/'Pillow-Licenses')
        dest.mkdir(exist_ok=True)
        (stage/'0').rename(targets[0])
        try:
            (stage/'1').rename(targets[1])
        except BaseException:
            targets[0].rename(stage/'0')
            raise
    print('Installed both Skylanes.',flush=True)
if __name__=='__main__':
    sys.stdout=sys.stderr=(Path(sys.argv[2]) if len(sys.argv)>2 else home/'test.log').open('w',encoding='utf-8',buffering=1)
    try:
        install(Path(sys.argv[1]).resolve())
    except BaseException as e:
        traceback.print_exc()
        (home/'error.txt').write_text(str(e).replace('\n',' ')[:600] or 'Build check failed. See log.',encoding='utf-16-le')
        sys.exit(1)
