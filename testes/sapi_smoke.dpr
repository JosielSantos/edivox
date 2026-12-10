program SapiSmoke;

{$apptype console}

uses Windows, SysUtils, dvsapi, dvsapglb;

var
    Log: TextFile;

procedure Note(const Text: string);
begin
    WriteLn(Log, Text);
    Flush(Log);
end;

procedure Check(Condition: Boolean; const Text: string);
begin
    if Condition then Exit;
    Note('FAIL: ' + Text);
    Halt(1);
end;

procedure CheckSpeech(Model: Integer; const ExpectedVoice: string);
var
    Info: TInfoSAPI;
    Params: TParamVoz;
    Voice, Index, Count: Integer;
    Started: QWord;
    Busy: Boolean;
begin
    Check(sapiInic(1, 0, 0, Model, ''), 'initializing SAPI');
    Count := sapiNumVozes;
    Check(Count > 0, 'enumerating voices');
    Voice := 0;
    for Index := 1 to Count do
    begin
        Info := Default(TInfoSAPI);
        sapiInfo(Index, Info);
        Note(IntToStr(Index) + '=' + Info.nomeVoz);
        if (Voice = 0) and ((ExpectedVoice = '') or
           (Pos(UpperCase(ExpectedVoice), UpperCase(Info.nomeVoz)) > 0)) then
            Voice := Index;
    end;
    Check(Voice <> 0, 'voice not found: ' + ExpectedVoice);

    sapiFim;
    Check(sapiInic(Voice, 0, 0, Model, ''), 'selecting voice');
    Params := Default(TParamVoz);
    sapiPegaParam(Params);
    Check((Params.voz = Voice) and (Params.tipoSapi = Model), 'checking selected voice');
    if Model <> 4 then
    begin
        Params.velocidade := 1;
        sapiMudaParam(Params);
        sapiPegaParam(Params);
        Check(Params.velocidade = 1, 'changing speech rate');
    end;

    sapiFala('Teste de voz: o sintetizador de trinta e dois bits fala com o editor de sessenta e quatro bits.');
    Started := GetTickCount64;
    repeat
        Busy := sapiAtivo(0);
        if not Busy then Sleep(10);
    until Busy or (GetTickCount64 - Started >= 500);
    Check(Busy, 'waiting for speech to begin');

    sapiReset;
    Started := GetTickCount64;
    repeat
        Busy := sapiAtivo(0);
        if Busy then Sleep(10);
    until not Busy or (GetTickCount64 - Started >= 2000);
    Check(not Busy, 'interrupting speech');
    sapiFim;
end;

begin
    if ParamCount < 2 then Halt(2);
    AssignFile(Log, ParamStr(1));
    Rewrite(Log);
    try
        if ParamStr(2) = 'invalid' then
            Check(not sapiInic(9999, 0, 0, 5, ''), 'rejecting an invalid SAPI 5 voice')
        else
            CheckSpeech(StrToInt(ParamStr(2)), ParamStr(3));
        Note('ok');
    finally
        CloseFile(Log);
    end;
end.
